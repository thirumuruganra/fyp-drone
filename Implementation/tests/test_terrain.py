import json
import sys
import tempfile
import unittest
from pathlib import Path

IMPLEMENTATION_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(IMPLEMENTATION_DIR))
FIXTURES = IMPLEMENTATION_DIR / "tests" / "fixtures"

import numpy as np
import networkx as nx

import config as cfg
from env_data import (BuildingIndex, ElevationGrid, ElevationProvider, ElevationUnavailable,
                      FlatProvider, LocalFrame, LocalRasterProvider, OpenMeteoElevationProvider,
                      OpenTopographyProvider, WeatherSnapshot, building_height_m,
                      fetch_elevations)
from module1_graph_builder import LatticeAirspaceBuilder

try:
    import shapely
    from shapely.geometry import box
    HAVE_SHAPELY = True
except ImportError:                                           # pragma: no cover
    HAVE_SHAPELY = False
try:
    import geopandas as gpd
    HAVE_GEOPANDAS = True
except ImportError:                                           # pragma: no cover
    HAVE_GEOPANDAS = False

CALM = WeatherSnapshot.calm()


class FakeResponse:
    def __init__(self, payload=None, text=""):
        self._payload, self.text = payload, text

    def raise_for_status(self):
        pass

    def json(self):
        return self._payload


class SlopeProvider(ElevationProvider):
    """Test DEM: rises 5 m per 0.001° of longitude."""
    name = "slope"

    def fetch(self, coords):
        return [(lon - 80.25) * 5000.0 for _, lon in coords]


# ── building heights ────────────────────────────────────────────────────────

class BuildingHeightTests(unittest.TestCase):
    def test_height_tag_wins_and_parses_units(self):
        self.assertEqual(building_height_m({"height": "24", "building:levels": "3"}), 24.0)
        self.assertEqual(building_height_m({"height": "12.5 m"}), 12.5)
        self.assertEqual(building_height_m({"height": "12;15"}), 12.0)
        self.assertAlmostEqual(building_height_m({"height": "100 ft"}), 30.48, places=2)

    def test_levels_times_three_metres(self):
        self.assertEqual(building_height_m({"building:levels": "5"}), 15.0)
        self.assertEqual(building_height_m({"building:levels": "2.5", "height": "yes"}), 7.5)

    def test_per_type_defaults(self):
        self.assertEqual(building_height_m({"building": "residential"}), 9.0)
        self.assertEqual(building_height_m({"building": "house"}), 9.0)
        self.assertEqual(building_height_m({"building": "commercial"}), 15.0)
        self.assertEqual(building_height_m({"building": "retail"}), 15.0)
        self.assertEqual(building_height_m({"building": "yes"}), 10.0)
        self.assertEqual(building_height_m({}), 10.0)

    def test_nonsense_and_non_positive_heights_fall_through(self):
        self.assertEqual(building_height_m({"height": "tall", "building": "yes"}), 10.0)
        self.assertEqual(building_height_m({"height": "0", "building:levels": "4"}), 12.0)
        self.assertEqual(building_height_m({"height": float("nan")}), 10.0)


# ── elevation grid and providers ────────────────────────────────────────────

class ElevationGridTests(unittest.TestCase):
    def setUp(self):
        self.grid = ElevationGrid(10.0, 20.0, 1.0, 1.0, [[0, 10], [20, 30]])

    def test_bilinear_sampling(self):
        self.assertAlmostEqual(self.grid.sample(10.0, 20.0), 0.0)
        self.assertAlmostEqual(self.grid.sample(10.5, 20.5), 15.0)
        self.assertAlmostEqual(self.grid.sample(11.0, 21.0), 30.0)

    def test_outside_the_grid_is_unavailable(self):
        with self.assertRaises(ElevationUnavailable):
            self.grid.sample(14.0, 20.5)

    def test_aaigrid_rows_run_north_to_south(self):
        text = ("ncols 2\nnrows 2\nxllcorner 20\nyllcorner 10\ncellsize 1\nNODATA_value -9999\n"
                "20 30\n0 10\n")
        grid = ElevationGrid.from_aaigrid(text)
        self.assertAlmostEqual(grid.sample(10.5, 20.5), 0.0)       # south-west cell centre
        self.assertAlmostEqual(grid.sample(11.5, 21.5), 30.0)      # north-east cell centre

    def test_aaigrid_nodata_is_unavailable(self):
        text = "ncols 2\nnrows 2\nxllcorner 0\nyllcorner 0\ncellsize 1\nNODATA_value -9999\n-9999 1\n1 1\n"
        with self.assertRaises(ElevationUnavailable):
            ElevationGrid.from_aaigrid(text).sample(1.0, 0.5)


class ProviderTests(unittest.TestCase):
    COORDS = [(12.98 + 0.001 * k, 80.25 + 0.001 * k) for k in range(250)]

    def test_flat_provider_returns_zeros(self):
        self.assertEqual(FlatProvider().fetch(self.COORDS[:3]), [0.0, 0.0, 0.0])

    def test_local_json_raster_matches_fixture_range(self):
        z = LocalRasterProvider(str(FIXTURES / "dem_thiruvanmiyur.json")).fetch(
            [(cfg.CENTER_LAT, cfg.CENTER_LON), (cfg.CENTER_LAT, cfg.CENTER_LON - 0.025),
             (cfg.CENTER_LAT, cfg.CENTER_LON + 0.01)])
        self.assertTrue(all(-10.0 < v < 30.0 for v in z))          # real COP30: coastal Chennai
        self.assertGreater(z[1], z[0])                              # higher inland (west)
        self.assertEqual(z[2], 0.0)                                 # Bay of Bengal (COP30 sea = 0)

    def test_local_raster_without_file_is_unavailable(self):
        with self.assertRaises(ElevationUnavailable):
            LocalRasterProvider(None).fetch(self.COORDS[:1])
        with self.assertRaises(ElevationUnavailable):
            LocalRasterProvider("/nonexistent/dem.tif").fetch(self.COORDS[:1])

    def test_open_meteo_batches_of_100_and_caches_on_disk(self):
        calls = []

        def fake_get(url, params=None, timeout=None):
            calls.append(params)
            n = len(params["latitude"].split(","))
            return FakeResponse({"elevation": [float(len(calls))] * n})

        provider = OpenMeteoElevationProvider(http_get=fake_get)
        with tempfile.TemporaryDirectory() as tmp:
            z = provider.elevations(self.COORDS, cache_dir=tmp)
            self.assertEqual([len(c["latitude"].split(",")) for c in calls], [100, 100, 50])
            self.assertEqual(z[0], 1.0)
            self.assertEqual(z[-1], 3.0)
            again = provider.elevations(self.COORDS, cache_dir=tmp)
            self.assertEqual(len(calls), 3)                          # served from the cache
            self.assertEqual(again, z)
            self.assertTrue((Path(tmp) / "elevation_open-meteo.json").exists())

    def test_cache_key_uses_rounded_coordinates(self):
        calls = []

        def fake_get(url, params=None, timeout=None):
            calls.append(1)
            return FakeResponse({"elevation": [7.0]})

        provider = OpenMeteoElevationProvider(http_get=fake_get)
        with tempfile.TemporaryDirectory() as tmp:
            provider.elevations([(12.9830001, 80.2594001)], cache_dir=tmp)
            provider.elevations([(12.9830004, 80.2593996)], cache_dir=tmp)
        self.assertEqual(len(calls), 1)

    def test_offline_with_missing_cache_is_unavailable(self):
        provider = OpenMeteoElevationProvider(http_get=lambda *a, **k: self.fail("no network offline"))
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ElevationUnavailable):
                provider.elevations(self.COORDS[:2], offline=True, cache_dir=tmp)

    def test_open_meteo_wrong_length_is_rejected(self):
        provider = OpenMeteoElevationProvider(
            http_get=lambda url, params=None, timeout=None: FakeResponse({"elevation": [1.0]}))
        with self.assertRaises(ElevationUnavailable):
            provider.fetch(self.COORDS[:3])

    def test_opentopography_needs_a_key(self):
        with self.assertRaises(ElevationUnavailable):
            OpenTopographyProvider(api_key="", http_get=lambda *a, **k: None).fetch(self.COORDS[:1])

    def test_opentopography_reads_aaigrid_and_sends_key(self):
        seen = {}
        text = ("ncols 3\nnrows 3\nxllcorner 80.0\nyllcorner 12.0\ncellsize 0.5\nNODATA_value -9999\n"
                "9 9 9\n5 5 5\n1 1 1\n")

        def fake_get(url, params=None, timeout=None):
            seen.update(params)
            return FakeResponse(text=text)

        provider = OpenTopographyProvider(api_key="secret", http_get=fake_get)
        z = provider.fetch([(12.25, 80.75)])                         # southern row centre
        self.assertAlmostEqual(z[0], 1.0)
        self.assertEqual(seen["API_Key"], "secret")
        self.assertEqual(seen["outputFormat"], "AAIGrid")
        self.assertEqual(seen["demtype"], cfg.DEM_PROVIDER_TYPE)

    def test_opentopography_key_comes_from_the_environment(self):
        import os
        old = os.environ.get(cfg.OPENTOPO_ENV_KEY)
        os.environ[cfg.OPENTOPO_ENV_KEY] = "from-env"
        try:
            self.assertEqual(OpenTopographyProvider().api_key, "from-env")
        finally:
            if old is None:
                del os.environ[cfg.OPENTOPO_ENV_KEY]
            else:
                os.environ[cfg.OPENTOPO_ENV_KEY] = old

    def test_chain_falls_through_to_next_provider_then_to_flat(self):
        with tempfile.TemporaryDirectory() as tmp:
            z, name = fetch_elevations(self.COORDS[:2], [LocalRasterProvider(None), SlopeProvider()],
                                       cache_dir=tmp)
            self.assertEqual(name, "slope")
            z, name = fetch_elevations(self.COORDS[:2], [LocalRasterProvider(None)], cache_dir=tmp)
            self.assertEqual(name, "flat")
            self.assertTrue(np.all(z == 0.0))


# ── building index ──────────────────────────────────────────────────────────

@unittest.skipUnless(HAVE_SHAPELY, "shapely not installed")
class BuildingIndexTests(unittest.TestCase):
    def setUp(self):
        self.idx = BuildingIndex([box(-10, -10, 10, 10), box(100, 0, 120, 20)], [40.0, 25.0])

    def test_cell_query_takes_the_tallest_touching_footprint(self):
        h = self.idx.max_height_in_cells([0, 110, 500], [0, 10, 500], half_m=50)
        self.assertEqual(list(h), [40.0, 25.0, 0.0])
        h = self.idx.max_height_in_cells([55], [5], half_m=50)       # touches both
        self.assertEqual(list(h), [40.0])

    def test_under_and_within(self):
        self.assertEqual(list(self.idx.tallest_under([0, 30], [0, 0])), [40.0, 0.0])
        self.assertEqual(list(self.idx.tallest_within([30, 60], [0, 0], 30.0)), [40.0, 0.0])

    def test_empty_index(self):
        empty = BuildingIndex.empty()
        self.assertEqual(len(empty), 0)
        self.assertEqual(list(empty.tallest_within([0], [0], 30.0)), [0.0])


# ── lattice with terrain and buildings ──────────────────────────────────────

def lattice(index=None, providers=None, box_m=1000.0):
    return LatticeAirspaceBuilder(box_m=box_m, weather=CALM, elevation_providers=providers,
                                  building_index=index).fetch_graph()


@unittest.skipUnless(HAVE_SHAPELY, "shapely not installed")
class LatticeTerrainTests(unittest.TestCase):
    CENTRE = 12                                                      # 5 × 5 lattice, node (2, 2)

    def test_default_is_the_flat_phase_one_lattice(self):
        G = lattice()
        for _, d in G.nodes(data=True):
            self.assertEqual((d["ground_elev_m"], d["bldg_h_m"], d["alt_amsl_m"]),
                             (0.0, 0.0, cfg.H_CRUISE_AGL))
        for _, _, d in G.edges(data=True):
            self.assertEqual((d["grade"], d["building"], d["terrain"], d["distance"]),
                             (0.0, 0.0, 0.0, d["d_h"]))

    def test_node_altitude_is_ground_plus_cruise_or_building_clearance(self):
        tall = BuildingIndex([box(-10, -10, 10, 10)], [50.0])        # in the centre node's cell
        G = lattice(index=tall, providers=[SlopeProvider()])
        c = G.nodes[self.CENTRE]
        self.assertEqual(c["bldg_h_m"], 50.0)
        self.assertEqual(c["agl_m"], 50.0 + cfg.CLEARANCE)
        self.assertAlmostEqual(c["alt_amsl_m"], c["ground_elev_m"] + 65.0, places=2)
        far = G.nodes[0]
        self.assertEqual((far["bldg_h_m"], far["agl_m"]), (0.0, cfg.H_CRUISE_AGL))
        self.assertAlmostEqual(far["alt_amsl_m"], far["ground_elev_m"] + cfg.H_CRUISE_AGL, places=2)

    def test_low_building_leaves_cruise_height(self):
        low = BuildingIndex([box(-10, -10, 10, 10)], [20.0])         # 20 + 15 < 60
        self.assertEqual(lattice(index=low).nodes[self.CENTRE]["agl_m"], cfg.H_CRUISE_AGL)

    def test_node_needing_more_than_120_m_is_blocked(self):
        towers = BuildingIndex([box(-10, -10, 10, 10)], [cfg.H_MAX_AGL - cfg.CLEARANCE + 1.0])
        G = lattice(index=towers)
        self.assertNotIn(self.CENTRE, G)
        self.assertEqual(G.number_of_nodes(), 24)
        self.assertEqual(G.graph["blocked_nodes"], 1)
        self.assertTrue(nx.is_strongly_connected(G))
        exactly = BuildingIndex([box(-10, -10, 10, 10)], [cfg.H_MAX_AGL - cfg.CLEARANCE])
        self.assertIn(self.CENTRE, lattice(index=exactly))           # 120 m AGL is allowed

    def test_all_altitudes_stay_within_the_legal_ceiling(self):
        G = LatticeAirspaceBuilder(weather=CALM, elevation_providers=[SlopeProvider()],
                                   building_index=_fixture_index()).fetch_graph()
        for _, d in G.nodes(data=True):
            self.assertLessEqual(d["agl_m"], cfg.H_MAX_AGL + 1e-9)
            self.assertGreaterEqual(d["agl_m"], cfg.H_CRUISE_AGL)

    def test_grade_and_distance_come_from_endpoint_altitudes(self):
        G = lattice(providers=[SlopeProvider()])
        u, v = 11, 12                                                 # eastbound, same row
        e, back = G[u][v], G[v][u]
        dalt = (G.nodes[v]["alt_amsl_m"] - G.nodes[u]["alt_amsl_m"]) / 1000.0
        self.assertGreater(e["grade"], 0.0)
        self.assertAlmostEqual(back["grade"], -e["grade"], places=4)
        self.assertAlmostEqual(e["grade"], dalt / e["d_h"], places=4)
        self.assertAlmostEqual(e["distance"], (e["d_h"] ** 2 + dalt ** 2) ** 0.5, places=4)
        self.assertGreater(e["distance"], e["d_h"])
        self.assertGreater(e["energy"], e["distance"])                # |grade| term
        self.assertAlmostEqual(e["energy"], back["energy"], places=4)  # |grade|: climb = descent

    def test_building_term_is_positive_near_a_footprint_and_zero_far_away(self):
        idx = BuildingIndex([box(-10, -10, 10, 10)], [30.0])
        G = lattice(index=idx)
        near, far = G[self.CENTRE][13], G[0][1]
        self.assertGreater(near["building"], 0.0)
        self.assertEqual(far["building"], 0.0)
        self.assertGreater(near["risk"], far["risk"])
        self.assertGreater(near["risk_components"]["building"], 0.0)

    def test_lower_margin_over_a_roof_means_more_building_risk(self):
        # Node altitude is max(60, h + 15): a 30 m roof leaves a 30 m margin at the
        # 60 m cruise height, a 44 m roof only 16 m.
        high = lattice(index=BuildingIndex([box(-10, -10, 10, 10)], [30.0]))[self.CENTRE][13]["building"]
        low = lattice(index=BuildingIndex([box(-10, -10, 10, 10)], [44.0]))[self.CENTRE][13]["building"]
        self.assertGreater(low, high)

    def test_terrain_term_follows_slope(self):
        flat = lattice()[11][12]["terrain"]
        sloped = lattice(providers=[SlopeProvider()])[11][12]["terrain"]
        self.assertEqual(flat, 0.0)
        self.assertGreater(sloped, 0.0)

    def test_low_margin_mid_edge_raises_terrain_risk(self):
        # Roof inside the far node's cell only: that node is lifted to 85 m, the near node
        # stays at 60 m, and the linear climb passes 70 m roof with < CLEARANCE to spare.
        idx = BuildingIndex([box(105, 105, 125, 125)], [70.0])
        G = lattice(index=idx)
        self.assertEqual(G.nodes[self.CENTRE]["agl_m"], cfg.H_CRUISE_AGL)
        self.assertEqual(G.nodes[18]["agl_m"], 70.0 + cfg.CLEARANCE)
        self.assertGreater(G[self.CENTRE][18]["terrain"], 0.5)
        self.assertEqual(G[self.CENTRE][13]["terrain"], 0.0)       # axis-aligned neighbour: clear


def _fixture_index():
    gdf = gpd.read_file(FIXTURES / "osm_buildings_thiruvanmiyur.geojson")
    return BuildingIndex.from_gdf(gdf, LocalFrame(cfg.CENTER_LAT, cfg.CENTER_LON))


# ── OSM layers and fixtures ─────────────────────────────────────────────────

@unittest.skipUnless(HAVE_SHAPELY and HAVE_GEOPANDAS, "shapely/geopandas not installed")
class OsmLayerTests(unittest.TestCase):
    def test_fixture_buildings_become_a_height_index(self):
        idx = _fixture_index()
        self.assertGreater(len(idx), 1000)                            # real OSM clip, not hand-drawn
        self.assertEqual(idx.heights.max(), 105.27)                   # tallest tagged roof in the 6 km clip
        self.assertTrue(set(np.round(idx.heights)) & {9.0, 10.0, 15.0})   # type defaults present

    def test_fixture_lattice_blocks_exactly_the_injected_tall_tower_node(self):
        real = _fixture_index()                       # real 105 m roofs already block a few nodes
        base = LatticeAirspaceBuilder(weather=CALM, building_index=real).fetch_graph().graph["blocked_nodes"]
        self.assertEqual(base, 4)
        tower = BuildingIndex(real.geoms + [box(887.5, -1312.5, 912.5, -1287.5)],
                              list(real.heights) + [118.0])  # 118 + 15 > 120 m
        G = LatticeAirspaceBuilder(weather=CALM, building_index=tower).fetch_graph()
        self.assertEqual(G.graph["blocked_nodes"], base + 1)
        self.assertEqual(G.number_of_nodes(), 900 - base - 1)
        self.assertTrue(any(d["building"] > 0 for *_, d in G.edges(data=True)))

    def test_layers_are_fetched_once_cached_as_geopackage_and_reused(self):
        from env_data import OSM_LAYER_TAGS, fetch_osm_layers
        src = gpd.read_file(FIXTURES / "osm_buildings_thiruvanmiyur.geojson")
        calls = []

        def fake_fetcher(lat, lon, dist, tags):
            calls.append(tags)
            if "building" not in tags:
                err = type("InsufficientResponseError", (Exception,), {})
                raise err("no matching features")
            return src.assign(element="way", id=range(len(src))).set_index(["element", "id"])

        with tempfile.TemporaryDirectory() as tmp:
            first = fetch_osm_layers(cache_dir=tmp, fetcher=fake_fetcher)
            self.assertEqual(len(calls), len(OSM_LAYER_TAGS))
            self.assertEqual(set(first), set(OSM_LAYER_TAGS))
            self.assertEqual(len(first["buildings"]), len(src))
            self.assertEqual(len(first["restricted"]), 0)
            self.assertTrue(list(Path(tmp).glob("osm_*.gpkg")))
            second = fetch_osm_layers(cache_dir=tmp, fetcher=lambda *a: self.fail("should use the cache"))
            self.assertEqual(len(second["buildings"]), len(src))

    def test_offline_without_cache_uses_fixture_only_when_asked(self):
        from env_data import fetch_osm_layers
        with tempfile.TemporaryDirectory() as tmp:
            none = fetch_osm_layers(cache_dir=tmp, offline=True)
            self.assertEqual(len(none["buildings"]), 0)
            fixture = fetch_osm_layers(cache_dir=tmp, offline=True, fixture_dir=str(FIXTURES))
            self.assertGreater(len(fixture["buildings"]), 1000)

    def test_all_empty_online_layers_raise_unless_allowed(self):
        from types import SimpleNamespace
        from unittest import mock
        import run_demo_osm
        from env_data import OSMDataError, _empty_layer, OSM_LAYER_TAGS, require_osm_data
        empty = {n: _empty_layer() for n in OSM_LAYER_TAGS}
        with self.assertRaises(OSMDataError):
            require_osm_data(empty)
        require_osm_data(empty, allow_empty=True)
        require_osm_data({**empty, "buildings": gpd.read_file(FIXTURES / "osm_buildings_thiruvanmiyur.geojson")})
        args = SimpleNamespace(offline=False, no_terrain=True, no_buildings=False, no_risk_layers=False,
                               manual_nfz=False, allow_empty=False)
        with mock.patch.object(run_demo_osm, "fetch_osm_layers", return_value=empty):
            with self.assertRaises(OSMDataError):
                run_demo_osm.load_environment(args)
            args.allow_empty = True
            run_demo_osm.load_environment(args)
            args.allow_empty, args.offline = False, True       # offline never raises
            run_demo_osm.load_environment(args)

    def test_local_osm_extract_is_filtered_clipped_and_cached(self):
        from env_data import fetch_osm_layers
        osm = ("<?xml version='1.0'?><osm version='0.6'>"
               "<node id='1' lat='12.9830' lon='80.2594'/><node id='2' lat='12.9830' lon='80.2600'/>"
               "<node id='3' lat='12.9835' lon='80.2600'/><node id='4' lat='12.9835' lon='80.2594'/>"
               "<node id='5' lat='12.9900' lon='80.2700'/><node id='6' lat='12.9910' lon='80.2700'/>"
               "<node id='7' lat='14.0' lon='81.0'/><node id='8' lat='14.0' lon='81.001'/>"
               "<node id='9' lat='14.001' lon='81.001'/>"
               "<way id='10'><nd ref='1'/><nd ref='2'/><nd ref='3'/><nd ref='4'/><nd ref='1'/>"
               "<tag k='building' v='yes'/><tag k='height' v='25'/><tag k='building:levels' v='7'/></way>"
               "<way id='11'><nd ref='5'/><nd ref='6'/><tag k='waterway' v='canal'/></way>"
               "<way id='12'><nd ref='5'/><nd ref='2'/><tag k='highway' v='primary'/></way>"
               "<way id='13'><nd ref='5'/><nd ref='6'/><tag k='highway' v='footway'/></way>"
               "<way id='14'><nd ref='7'/><nd ref='8'/><nd ref='9'/><nd ref='7'/><tag k='building' v='yes'/></way>"
               "</osm>")                                      # way 14 lies ~150 km away: outside the radius
        with tempfile.TemporaryDirectory() as tmp:
            pbf = Path(tmp) / "t.osm"
            pbf.write_text(osm, encoding="utf-8")
            cache = Path(tmp) / "cache"
            layers = fetch_osm_layers(cache_dir=str(cache), offline=True, pbf_path=str(pbf))
            self.assertEqual(len(layers["buildings"]), 1)           # far building clipped away
            self.assertEqual(layers["buildings"].iloc[0]["height"], "25")
            self.assertEqual(layers["buildings"].iloc[0]["building:levels"], "7")
            self.assertEqual(len(layers["water"]), 1)               # waterway tag from other_tags/columns
            self.assertEqual(layers["water"].iloc[0]["waterway"], "canal")
            self.assertEqual(len(layers["landuse"]), 1)             # primary road kept, footway dropped
            self.assertEqual(layers["landuse"].iloc[0]["highway"], "primary")
            self.assertEqual(len(layers["restricted"]), 0)
            self.assertTrue(list(cache.glob("osm_*.gpkg")))
            pbf.unlink()                                            # second call: GeoPackage cache wins
            again = fetch_osm_layers(cache_dir=str(cache), offline=True, pbf_path=str(pbf))
            self.assertEqual(len(again["buildings"]), 1)
            with self.assertRaises(FileNotFoundError):
                fetch_osm_layers(cache_dir=tmp, offline=True, pbf_path=str(pbf))

    def test_downloaded_extract_replaces_overpass_on_online_runs(self):
        import os
        from unittest import mock
        import env_data
        osm = ("<?xml version='1.0'?><osm version='0.6'>"
               "<node id='1' lat='12.9830' lon='80.2594'/><node id='2' lat='12.9830' lon='80.2600'/>"
               "<node id='3' lat='12.9835' lon='80.2600'/><node id='4' lat='12.9835' lon='80.2594'/>"
               "<way id='10'><nd ref='1'/><nd ref='2'/><nd ref='3'/><nd ref='4'/><nd ref='1'/>"
               "<tag k='building' v='yes'/></way>"
               "<way id='11'><nd ref='1'/><nd ref='3'/><tag k='highway' v='residential'/></way></osm>")
        with tempfile.TemporaryDirectory() as tmp:
            pbf = Path(tmp) / "default.osm"
            pbf.write_text(osm, encoding="utf-8")
            with mock.patch.object(env_data, "DEFAULT_PBF", str(pbf)), \
                    mock.patch.object(cfg, "OSM_PBF_PATH", ""), \
                    mock.patch.dict(os.environ, {cfg.OSM_PBF_ENV: ""}), \
                    mock.patch("overpass_client.fetch_osm_features", side_effect=AssertionError("Overpass used")):
                self.assertEqual(env_data._osm_extract(None, offline=True), "")          # fixtures stay offline
                self.assertEqual(env_data._osm_extract(None, offline=False, fetcher=print), "")
                layers = env_data.fetch_osm_layers(cache_dir=str(Path(tmp) / "c"), offline=False)
                self.assertEqual(len(layers["buildings"]), 1)
                roads = env_data.fetch_osm_roads(cache_dir=str(Path(tmp) / "c"), offline=False)
                self.assertEqual(len(roads), 1)

    def test_failed_live_fetch_falls_back_cleanly(self):
        from env_data import fetch_osm_layers

        def broken(lat, lon, dist, tags):
            raise ConnectionError("blocked")

        with tempfile.TemporaryDirectory() as tmp:
            layers = fetch_osm_layers(cache_dir=tmp, fetcher=broken)
        self.assertEqual(len(layers["buildings"]), 0)


class LocalFrameTests(unittest.TestCase):
    def test_round_trip_and_scale(self):
        f = LocalFrame(12.983, 80.2594)
        lat, lon = f.to_latlon(1000.0, 2000.0)
        x, y = f.to_local(lat, lon)
        self.assertAlmostEqual(float(x), 1000.0, places=6)
        self.assertAlmostEqual(float(y), 2000.0, places=6)
        self.assertLess(f.m_per_deg_lon, f.m_per_deg_lat)           # cos(lat) shrink


if __name__ == "__main__":
    unittest.main()
