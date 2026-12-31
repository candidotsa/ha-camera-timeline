# Camera Timeline

Go back in time on your yi-hack and Dafang cameras, as in the original app. Made by AI (Claude).

## What you need

Cameras with an SD card and one of these firmwares, set to record **all the time**:

- **yi-hack** (MStar, Allwinner, Allwinner-v2): turn off "Save video only on motion".
- **Dafang**, [2.6.0 or newer](https://github.com/candidotsa/Xiaomi-Dafang-Hacks): turn on
  **Live > Record all the time**.

If a camera only records when there is motion, you see just those videos.

## Configuration

```yaml
cameras:
  - name: Front door
    host: 192.168.1.50
    username: root
    password: the password of its web interface
    live: front_door
    motion_entity: binary_sensor.front_door_motion
go2rtc_url: http://172.30.32.1:1984
copy_to: ""
keep_free_percent: 10
max_days: 0
```

- `live` (optional): the name of the camera's stream in go2rtc, for the **Live** button.
- `go2rtc_username` and `go2rtc_password` (optional): needed when go2rtc asks for a password
  (`api: username, password` in its configuration).
- `live_small` (optional): a second go2rtc stream with a smaller picture. In yi-hack, set
  **RTSP Stream** to *Both*, and add `rtsp://CAMERA/ch0_1.h264` to go2rtc under another name.
- `copy` (optional): which of its videos are copied to the disk: `all`, `movement` (only the
  videos with motion; only the Dafang reports it) or `none`. Copying keeps the camera busy, so try
  this if one becomes slow.
- `motion_entity` (optional): a Home Assistant sensor that is on while there is motion. The Dafang
  marks motion without it.

In Home Assistant, the Configuration tab shows these options with names and descriptions in your
language (English or Portuguese).

## Users

Home Assistant administrators always see every camera. Other people see none until you add them:

```yaml
users:
  - name: Mary
    cameras: Garden, Garage
  - name: John
```

`name` is the person's name or username in Home Assistant. Without `cameras`, they see all of them.
The app is in everyone's sidebar, but people who are not on the list only find a message there.

## Quality

The **Auto** button switches between High and Low. Low uses less mobile data:

- Recordings: many Yi cameras store a 640×360 picture in each video alongside the full one, and
  the app sends only the small one. If a camera does not, you see the normal video.
- Live: the `live_small` stream, or the normal one if there is none.

Auto picks Low when the phone reports that it is on mobile data. iPhones do not report it, so there
you have to choose. The size of the picture you are watching is shown in the corner.

## Moving the camera and talking

While you watch a camera live:

- The arrows move it, if yi-hack reports that it has a motor. Hold an arrow to keep it moving.
- Hold the microphone button, talk, and let go: the camera plays what you said, up to 15 seconds.
  It is not a phone call: your voice is sent when you let go. It also works away from home, because
  it goes through Home Assistant rather than straight to the camera.

Browsers only allow the microphone on pages opened over **https**. The speaker has to be turned on
in yi-hack. Everyone who can see a camera in the app can move it and talk through it.

## Copies on a disk

Without copies, nothing is stored in Home Assistant: videos are read from the SD card when you
watch them. To keep more days, and to still have the videos if a camera is stolen:

1. Add a disk in **Settings > System > Storage > Add storage**, type **Local disk** (or a network
   storage), usage **Media**. Do not use "Move data disk", which moves all of Home Assistant to the
   disk and erases what is on it.
2. Enter its name in `copy_to`.

The newest videos are copied first, and the oldest are deleted when the disk has less than
`keep_free_percent` free. If the disk is missing, the app stops copying instead of filling up the
Home Assistant disk. Leave the media folder out of your backups.

To try it without another disk, use a folder on the Home Assistant disk for a few hours: enter a
name such as `cameras` in `copy_to`, set `max_hours`, and turn on `allow_system_disk`. The app
creates the folder, deletes anything older, and always leaves at least 5 GB free. Turning copies
off does not delete the files: remove the folder from the media folder yourself.

At 2000 kbps, each camera needs about 22 GB a day.

## Good to know

- The last minute appears once the camera has finished recording it.
- The arrow keys move 10 seconds (one minute with Shift), and the space bar plays and pauses.
- Times follow the Home Assistant time zone. The cameras must be in the same time zone.
- The app only reads from the cameras. It never deletes anything from their SD cards.
- H.265 recordings only play in some browsers.
