# Camera Timeline for Home Assistant

Go back in time on your cameras with [yi-hack](https://github.com/roleoroleo) or
[Dafang](https://github.com/candidotsa/Xiaomi-Dafang-Hacks) firmware, as in the original app: drag
the timeline to any moment of the day, and the recording plays from there.

![The app, with a simulated camera](images/desktop.png)

- All the cameras in one page, also on the phone, through Home Assistant
- Reads what the cameras already record on their cards: no other recorder is needed
- Zoom from 24 hours to 10 minutes, up to 8× speed, and buttons to jump between movements
- Live picture from go2rtc
- Optional copies to a disk, deleting the oldest when it is almost full

**First version**, made by AI (Claude) and tested only with simulated cameras. Tell us in the
[issues](https://github.com/candidotsa/ha-camera-timeline/issues) how it goes with yours.

## Installation

1. In Home Assistant, **Settings > Apps > Install app**, open the menu at the top, **Repositories**, and
   add `https://github.com/candidotsa/ha-camera-timeline`.
2. Install **Camera Timeline** (Home Assistant builds it, which takes a few minutes).
3. Fill in the [configuration](camera_timeline/DOCS.md#configuration), start it and turn on **Show in
   sidebar**.

## To try it without cameras

`camera_timeline/tests/fake_cameras.py` makes six cameras that do not exist.
