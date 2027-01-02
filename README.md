# Camera Timeline for Home Assistant

[Português](README.pt.md)

Go back in time on your cameras with [yi-hack](https://github.com/roleoroleo) or
[Dafang](https://github.com/candidotsa/Xiaomi-Dafang-Hacks) firmware, as in the original app: drag
the timeline to any moment, from one day to the next, and the recording plays from there.

<p>
  <img src="images/desktop.png" alt="The timeline of a simulated camera, with motion marks and copies" width="64%">
  <img src="images/phone.jpg" alt="Live view on a phone, with the arrows to move the camera and the button to talk" width="30%">
</p>

<sub>On the left, a simulated camera; on the right, a real one, live on a phone with the interface in Portuguese.</sub>

- All your cameras on one page, also on the phone, through Home Assistant
- Plays what the cameras already record on their SD cards: no other recorder needed
- Zoom from 24 hours down to 10 minutes, up to 8× speed, and buttons to jump between motion events
- Live view from go2rtc, with arrows to move cameras that have a motor and a button to talk
  through the camera
- Choose which cameras each Home Assistant user can see
- Optional copies to a disk, deleting the oldest when it is almost full

**Early version**, made by AI (Claude) and tested mainly with simulated cameras. Let us know in the
[issues](https://github.com/candidotsa/ha-camera-timeline/issues) how it works with yours.

## Installation

1. In Home Assistant, go to **Settings > Apps > Install app**, open the menu at the top right,
   choose **Repositories** and add `https://github.com/candidotsa/ha-camera-timeline`.
2. Install **Camera Timeline** (Home Assistant builds it, which takes a few minutes).
3. Fill in the [configuration](camera_timeline/DOCS.md#configuration), start the app and turn on
   **Show in sidebar**.

## Without Home Assistant

It also runs in a Docker container with its own sign-in, such as on a Synology NAS:
[step by step on a Synology](docker/SYNOLOGY.md), or [any other computer with Docker](docker/README.md).

## Trying it without cameras

`camera_timeline/tests/fake_cameras.py` simulates six cameras (it needs ffmpeg). They answer on
127.0.1.1 to 127.0.1.6, port 8800, with the username `root` and the password `fake`.

## Translations

Everything is written in English, with a Portuguese translation:

| Part | File |
|---|---|
| App options (Configuration tab) | `camera_timeline/translations/<language>.yaml` |
| The page itself | the `WORDS` table in `camera_timeline/app/public/app.js` |

To add a language, copy the English entries, translate them and open a pull request.
