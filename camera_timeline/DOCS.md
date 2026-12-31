# Camera Timeline

Go back in time on your yi-hack cameras, as in the original app. Made by AI (Claude).

## What you need

Cameras with a card and one of these firmwares, recording **all the time**:

- **yi-hack** (MStar, Allwinner, Allwinner-v2): turn off "Save video only on motion".
- **Dafang**, [2.6.0 or newer](https://github.com/candidotsa/Xiaomi-Dafang-Hacks): turn on
  **Live > Record all the time**.

With a camera that only records movement, you see just those videos.

## Configuration

```yaml
cameras:
  - name: Front door
    host: 192.168.1.50
    username: root
    password: the password of its web page
    live: front_door
    motion_entity: binary_sensor.front_door_motion
go2rtc_url: http://172.30.32.1:1984
copy_to: ""
keep_free_percent: 10
max_days: 0
```

- `live` (optional): the name of the camera's stream in go2rtc, for the **Live** button.
- `go2rtc_username` and `go2rtc_password` (optional): needed when the page of go2rtc asks for a
  password (`api: username, password` in its configuration).
- `live_small` (optional): a second stream in go2rtc with a smaller picture. In yi-hack, set
  **RTSP Stream** to *Both*, and add `rtsp://CAMERA/ch0_1.h264` to go2rtc with another name.
- `copy` (optional): which of its videos are copied to the disk: `all`, `movement` (only the Dafang
  says which ones have it) or `none`. The copies are work for the camera: try this if one is slow.
- `motion_entity` (optional): a sensor of Home Assistant that is on when there is movement. The
  Dafang does not need it to mark the movement.

## Users

The administrators of Home Assistant always see all the cameras. The others see none until you add
them:

```yaml
users:
  - name: Mary
    cameras: Garden, Garage
  - name: John
```

`name` is the name or the user name that the person has in Home Assistant. Without `cameras`, the
person sees all of them. The app is in the sidebar of everybody, but who is not in the list only
finds a message there.

## Quality

The **Auto** button changes to High and Low. Low uses less mobile data:

- Recordings: many Yi cameras put a 640x360 picture in each video, next to the big one, and the app
  sends only that one. If a camera does not do it, you see the normal video.
- Live: the stream of `live_small`, or the normal one without it.

Auto is Low when the phone says that it is on mobile data. The iPhone does not say it, so there you
have to choose. The picture that you are seeing has its size in the corner.

## Moving the camera and talking

While you see a camera live:

- The arrows move it, if yi-hack says that it has a motor. Hold an arrow to go on moving.
- Hold the microphone, talk, and let go: the camera plays what you said, up to 15 seconds. It is not
  a phone call: the voice goes when you let go. It works away from home too, because it goes
  through Home Assistant and not straight to the camera.

Browsers only give the microphone to pages opened with **https**. The speaker has to be on in
yi-hack. Everybody who sees a camera in the app can move it and talk through it.

## Copies on a disk

Without copies, nothing is stored in Home Assistant: the videos come from the card when you look at
them. To keep more days, and to have the videos if a camera is stolen:

1. Add a disk in **Settings > System > Storage > Add storage**, type **Local disk** (or a network
   storage), usage **Media**. Do not use "Move data disk", which moves all of Home Assistant and
   deletes what the disk has.
2. Write its name in `copy_to`.

The newest videos are copied first, and the oldest are deleted when the disk has less than
`keep_free_percent` free. If the disk is not there, the app stops copying instead of filling the
disk of Home Assistant. Leave the media folder out of your backups.

To try it without another disk, use a folder of Home Assistant for some hours: write a name such as
`cameras` in `copy_to`, set `max_hours`, and turn on `allow_system_disk`. The app creates the folder,
deletes what is older, and leaves at least 5 GB free. Turning the copies off does not delete the
files: delete the folder from the media folder yourself.

At 2000 kbps, each camera needs about 22 GB a day.

## Good to know

- The last minute appears when the camera finishes it.
- The arrows move 10 seconds (one minute with Shift), and the space bar plays and pauses.
- The times are the ones of Home Assistant. The cameras must be in the same time zone.
- The administrators of Home Assistant see all the cameras, and the others only what `users` gives them.
- The app only reads the cameras. It never deletes anything from their cards.
- H.265 recordings only play in some browsers.
