# Plan D: hardware implementation

Target: bench setup + first flights by Review 2 (21–22 Jan 2027), planner flights by Review 3 (25–26 Feb 2027).

## H0: parts and paperwork (this week)

**Parts list**

- F450 frame, 4 motors of about 920 KV, 30 A ESCs, 10×4.5 props.
- 4S 5000 mAh LiPo (matches `BATTERY_WH` 74 in config), balance charger, LiPo safe bag.
- Pixhawk (2.4.8 or 6C), GPS with compass (M8N/M10), power module.
- RC transmitter and receiver, 8 or more channels.
- Telemetry radio: **433 MHz** version, not 915 MHz (915 MHz is not licence-free in India).
- Landing gear (tall legs), payload box, prop guards. No release mechanism: the drone lands and the package is taken by hand.
- No companion computer: Tier 1 and Tier 2 both run on the laptop, and the mission goes up over the telemetry radio. Tier 2 needs almost no compute, so a ground station is enough. Say this to the panel, because the context doc lists an RPi 5.

**Weight**

Rough estimate for frame + electronics + battery: about 1.35 kg (`M_UAV_KG` 1.5 stays a safe upper bound). Adding the 1.0 kg payload class gives about 2.35 kg, which puts the drone in the "small" category (over 2 kg) under Drone Rules 2021, with stricter rules. Either keep take-off weight under 2 kg (micro: cap payload at about 0.5 kg or use a smaller battery) or plan for the small-category paperwork.

**Rules** (not verified, check yourself)

- Check whether the Drone Rules 2021 R&D exemption for educational institutions covers the project.
- Check the SSN campus zone on the Digital Sky airspace map (likely green, confirm).
- Get a permission letter from the college. Fly only on campus, never over people.

## H1: bench setup, no props (late Dec)

1. Flash ArduCopter. In Mission Planner or QGroundControl: set frame type, calibrate accelerometer, compass, radio and ESCs, run the motor test.
2. Calibrate the power module (feeds Plan A).
3. Set failsafes: RC loss → RTL or land, low battery → land, geofence on.
4. Load a `.waypoints` file from `Implementation/mission_export.py` into QGroundControl. Closes the open "mission import not checked" item, no flight needed.

## H2: ground station link (early Jan)

1. Connect the telemetry radio to the laptop (USB) and the Pixhawk TELEM1 (`SERIAL1_PROTOCOL=2`, baud 57600, the radio default).
2. Reuse `Simulation/sitl_mission_runner.py` (pymavlink): change the connection string from SITL TCP to the radio's COM port at 57600. Same code, real flight controller.
3. Run Tier 1 (front stored) and Tier 2 on the laptop. Measure time from tag entry to mission uploaded over the radio (latency objective). Upload is slower than a wired link, a few seconds for a short mission.
4. Payload handover by hand: after LAND, wait until the motors stop and the pilot confirms disarmed with the safety switch engaged, then unload. No mission change.

## H3: first flights (mid Jan, before Review 2)

1. Low hover in STABILIZE, then ALTHOLD. Run AUTOTUNE. Check vibration in the logs (VIBE under 30).
2. LOITER, then a short AUTO mission with 2–3 waypoints at low height.
3. Hover tests with payload: battery data for Plan A.

## H4: planner flights (Feb, before Review 3)

1. Add a campus region (box of about 1 km, real OSM) as a new area in `config.py`. Build the front and flight-check it with the existing route clearance check.
2. Fly the Tier 2 pick for 2–3 presets. Measure route error and landing offset, adapting `Simulation/evaluate_gazebo_run.py` to read real flight logs.
3. Every flight: checklist, a spotter, kill switch tested.

## Parts to buy

Prices are in INR including GST, taken from listings in December 2026. Prices and stock change often, so check each page before you order.

| Part | Qty | Price (₹) | Buy |
|---|---|---|---|
| F450 frame with integrated PCB | 1 | 759 | [Robu](https://robu.in/product/q450-quadcopter-frame-with-arm-with-integrated-pcb/) |
| 2212 920KV motor, 2 CW + 2 CCW | 4 | 2,564 (CW 729, CCW 553) | [Robocraze CW](https://robocraze.com/products/2212-920kv-brushless-motor-black-cw), [Robocraze CCW](https://robocraze.com/products/2212-920kv-brushless-motor-silver-ccw) |
| BLS-MAX BLHeli 30A ESC | 4 | 3,872 (968 each) | [Quartz](https://quartzcomponents.com/products/bls-max-blheli-series-30a-esc-brushless-dc-motor-electronic-speed-controller-with-oneshot-original) |
| 1045 propeller pair, CW + CCW (2 to fly, 2 spare) | 4 pairs | 196 (49 a pair) | [Quartz](https://quartzcomponents.com/collections/drone-components/products/1045-drone-propeller-blade-set-cw-and-ccw-pair) |
| Pro-Range 4S 5200 mAh 40C LiPo | 1 | 5,411–5,779 | [Robu](https://robu.in/product/orange-5200mah-4s-40c-lithium-polymer-battery-pack-lipo/) |
| iMAX B6 80 W balance charger | 1 | 1,948 | [Robu](https://robu.in/product/imax-b6-80w-6a-charger-discharger-1-6-cells/) |
| LiPo fire-resistant bag (215×165×120 mm) | 1 | 618 | [Robu](https://robu.in/product/large-space-fire-and-water-resistant-lipo-battery-bag/) |
| Pixhawk 2.4.8 | 1 | 6,799 | [Robu](https://robu.in/product/pixhawk-px4-autopilot-pix-2-4-8-32-bit-flight-controller/) |
| NEO-M8N GPS with compass | 1 | 2,138 | [Robocraze](https://robocraze.com/products/neo-m8n-gps-module-with-compass-for-apm-ardupilot) |
| Power module, XT60 | 1 | 572 | [Robocraze](https://robocraze.com/products/5-3v-3a-apm-power-module-with-xt60-connector) |
| FlySky FS-i6X transmitter + FS-iA10B 10-channel receiver | 1 | 5,602 | [Quartz](https://quartzcomponents.com/products/flysky-fs-i6x-2-4ghz-6ch-afhds-2a-rc-transmitter-with-fs-ia10b-2-4ghz-10ch-receiver) |
| 3DR telemetry radio, 433 MHz 500 mW, with OTG | 1 pair | 5,534 | [Robocraze](https://robocraze.com/products/3dr-radio-telemetry-kit) |
| High landing gear kit, F450 (about 75 g, 150 mm clearance) | 1 | 164 | [Robocraze](https://robocraze.com/products/high-landing-gear-kit-for-quadcopter-drone) |
| F450 prop guards, set of 4 | 1 | 384 | [Robocraze](https://robocraze.com/products/4pcs-set-diy-quadcopter-f450-550-propeller-guard) |
| **Total** | | **about 36,600** | |

Notes:

- **Battery:** no 4S 5000 mAh LiPo was listed, so the table has the 5200 mAh pack (about 77 Wh). Either set `BATTERY_WH` to 77 or keep 74 as a conservative value. The Robu page showed it out of stock. [Neurofly 5200 mAh 4S 35C](https://robocraze.com/products/neurofly-5200mah-4s-14-8v-35c-high-discharge-lipo-battery-pack) on Robocraze is a backup (price not seen).
- **Charger:** the plain iMAX B6 needs a 12 V DC supply (not included). Either buy a 12 V 5 A adapter or get the B6AC, which has the supply built in.
- **Pixhawk:** cheap 2.4.8 boards are usually clones. They work with ArduCopter, but check the board before flying.
- **Payload box:** not in the table. Make a light box (under 100 g) and strap it under the centre of the frame. Check it clears the battery and the ground.
- **Cheaper option:** [Robocraze F450 kit](https://robocraze.com/products/f450-quadcopter-frame-kit-with-a2212-kv1000-brushless-motor-and-4-30a-esc-and-2-pair-1045-propeller) at about 4,059 includes the frame, A2212 1000 KV motors, 30 A ESCs and props, against about 7,400 for those bought separately. The motors are 1000 KV, not 920 KV. A2212 1000 KV motors are usually meant for 2S–3S, so do not pair this kit's motors and 10-inch props with the 4S pack.
- **Motor concern, settle before ordering:** many generic 2212 920 KV motors are meant for 3S with 10-inch props. On 4S they may run hot and have little spare thrust with a payload. Choose a motor rated for 4S with 1045 props (for example 2216, about 880 KV) whose thrust table shows at least 1 kg per motor and full-throttle current under about 25 A. If keeping 2212 920 KV, get its thrust table first. This is general hobby knowledge, not checked against a datasheet. The 920 KV black CW motor in the table showed sold out.
