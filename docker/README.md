# Camera Timeline without Home Assistant

[Português](README.pt.md)

The same app in a Docker container, with its own sign-in: on a Synology NAS, or on any computer with
Docker. Made by AI (Claude). With Home Assistant, use [the app](../README.md) instead, and never
both with the same cameras: two at the same time are too much work for them.

**Early version**, tested with simulated cameras and not yet on a real Synology. Tell us in the
[issues](https://github.com/candidotsa/ha-camera-timeline/issues) how it goes.

## What you need

- Cameras with an SD card, recording all the time, with [one of these firmwares](../camera_timeline/DOCS.md#what-you-need)
- A Synology with DSM 7.2 or newer and **Container Manager** (Package Center shows it if your model
  has it), or Docker with Compose, on amd64 or arm64

## On a Synology

Follow the [step-by-step guide](SYNOLOGY.md): it goes from checking the NAS to the phone, with what to do
when something fails.

## On another computer with Docker

Put `docker-compose.yaml` in a folder, `config.yaml` in the folder `data` inside it, and run
`docker compose up -d`. To update, `docker compose pull && docker compose up -d`.

To build the image yourself, from the top folder of this repository:
`docker build -f docker/Dockerfile -t ghcr.io/candidotsa/camera-timeline .`

## The configuration

| Option | What it does |
|---|---|
| `users` | `name` and `password` (at least 8 characters) of each person. With `cameras`, they see only those |
| `cameras` | `name`, `host`, `username` and `password` of its web page, and `port` if it is not 80 |
| `copy_to` | `copies` to copy the videos to the NAS, or `""` to keep them only on the cards |
| `max_gb` | The most space for the copies, in GB. The oldest are deleted |
| `keep_free_percent` | Delete the oldest too when the disk has less than this free |
| `max_days` | Delete the ones that are older than this. `0` is no limit |
| `home_assistant` | `url` and `token`, only to mark the motion of the Yi cameras (see below) |

- **Live** works by itself: each camera says where its picture is, if its RTSP is on. To use another
  one, write its address in `live`, such as `rtsp://192.168.1.50/ch0_0.h264`.
- **Motion**: the Dafang marks it by itself. The Yi cameras do not say it in their recordings, so
  without Home Assistant their timeline has no motion marks. With it, add `motion_entity` to each one.
- The other options of a camera are [the same as in Home Assistant](../camera_timeline/DOCS.md#configuration).

## Away from home, and the microphone

Do not open port 8099 to the internet: the passwords would travel without protection. Use a VPN (on a
Synology, **VPN Server** or **Tailscale**), or https.

The button to talk only works over **https**. On a Synology: **Control Panel > Login Portal >
Advanced > Reverse Proxy > Create**, with HTTPS and a free port as the source, and
`http`, `localhost`, `8099` as the destination. In **Custom Header**, choose **Create > WebSocket**,
or the live picture will not work.

## Good to know

- The passwords are in `config.yaml`, so only let in the folder whoever may see them.
- After four wrong passwords, each new attempt has to wait longer, up to five minutes.
- Each browser stays signed in for 90 days after the last visit. Changing the password of a person
  signs out all their browsers.
