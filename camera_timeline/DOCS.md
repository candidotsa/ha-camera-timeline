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
- `motion_entity` (optional): a sensor of Home Assistant that is on when there is movement. The
  Dafang does not need it to mark the movement.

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

At 2000 kbps, each camera needs about 22 GB a day.

## Good to know

- The last minute appears when the camera finishes it.
- The arrows move 10 seconds (one minute with Shift), and the space bar plays and pauses.
- The times are the ones of Home Assistant. The cameras must be in the same time zone.
- Only administrators see the app in the sidebar.
- The app only reads the cameras. It never deletes anything from their cards.
- H.265 recordings only play in some browsers.
