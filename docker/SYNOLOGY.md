# Camera Timeline on a Synology, step by step

[Português](SYNOLOGY.pt.md) · Guide made by AI (Claude)

It takes about 30 minutes, with no command line and no Home Assistant. The name of a button may be
slightly different in your version of DSM.

**Early version:** it has not been tried on a real Synology yet. If a step is not as it says here, tell
us in the [issues](https://github.com/candidotsa/ha-camera-timeline/issues).

- [1. Check the NAS](#1-check-the-nas)
- [2. Prepare the cameras](#2-prepare-the-cameras)
- [3. Create the folders](#3-create-the-folders)
- [4. Write the configuration](#4-write-the-configuration)
- [5. Create the project](#5-create-the-project)
- [6. Sign in and try it](#6-sign-in-and-try-it)
- [7. Watch away from home](#7-watch-away-from-home)
- [8. Turn on the microphone (HTTPS)](#8-turn-on-the-microphone-https)
- [9. Change and update](#9-change-and-update)
- [If it does not work](#if-it-does-not-work)

## 1. Check the NAS

1. Sign in to DSM, the page of the NAS, with an administrator account.
2. Open **Control Panel > Info Center**. The version has to be **DSM 7.2** or newer.
3. Open **Package Center**, search for **Container Manager** and install it. If it is not there, your
   model does not support it, and this app does not work on it.
4. Write down the **address of the NAS** in your network, such as `192.168.1.10`. It is in **Control
   Panel > Network > Network Interface**.

## 2. Prepare the cameras

The cameras need an SD card and one of these firmwares: **yi-hack**, or
[**Dafang** 2.6.0 or newer](https://github.com/candidotsa/Xiaomi-Dafang-Hacks).

For each camera:

1. Open its page in the browser and **write down the address**, such as `http://192.168.1.50`. If there
   is a number at the end, as in `http://192.168.1.50:8080`, that is the **port**: write it down too.
2. Write down the **username and password** of that page.
3. Make it **record all the time**:
   - yi-hack: turn off **Save Video on Motion**.
   - Dafang: turn on **Live > Record all the time**.
4. For the live view, check that **RTSP** is on.
5. In your router, reserve a **fixed address** for each camera. If the address changes, the app does not
   find it any more.

## 3. Create the folders

**For the configuration:**

1. Open **File Station**. The shared folder `docker` should be there, created by Container Manager. If
   it is not, create it as the one below.
2. Inside `docker`, create the folder `camera-timeline`.
3. Inside `camera-timeline`, create the folder `data`.

**For the copies of the videos:**

4. Open **Control Panel > Shared Folder > Create**.
5. Call it `cameras` and choose the volume, usually **Volume 1**. Leave the rest as it is.

At the end you need these two folders, with the names in lower case:

```
docker/camera-timeline/data
cameras
```

## 4. Write the configuration

1. On your computer, open a plain text editor (**Notepad** on Windows). Word does not work for this.
2. Paste this:

```yaml
users:
  - name: anna
    password: "choose a password"

cameras:
  - name: Front door
    host: 192.168.1.50
    username: root
    password: "the password of the camera"
  - name: Garden
    host: 192.168.1.51
    username: root
    password: "the password of the camera"

copy_to: copies
max_gb: 200
keep_free_percent: 10
```

3. Change what is yours:
   - In `users`, the **name and password that you will use to sign in to the app**, with at least 8
     characters. Do not use the ones of the NAS or of the cameras.
   - In `cameras`, each camera with the name you like, its address (`host`, without `http://`), and the
     username and password of its page. For more cameras, repeat the four lines.
   - If the address of a camera had a port, add a line `port: 8080` under `host`.
   - In `max_gb`, the most space for the copies. Each camera needs about **22 GB a day** at 2000 kbps:
     200 GB are some 4 days of two cameras. When it is full, the oldest are deleted.
4. Three things to mind, because this kind of file is strict:
   - Use **spaces**, never the Tab key, and keep the lines aligned as in the example.
   - Keep the passwords in quotes. If one has `"` or `\`, use single quotes: `'like this'`.
   - Leave a space after each colon.
5. Save it with the exact name **`config.yaml`**. In Notepad, choose **All files** in **Save as type**,
   or it becomes `config.yaml.txt` and the app does not find it.
6. In **File Station**, open `docker/camera-timeline/data` and drag `config.yaml` into it.

**For more people**, add them to `users`. With `cameras`, a person sees only those; without it, all:

```yaml
users:
  - name: anna
    password: "the password of anna"
  - name: john
    password: "the password of john"
    cameras: Garden
```

## 5. Create the project

1. Open **Container Manager**, choose **Project** on the left and click **Create**.
2. In **Project name**, write `camera-timeline`.
3. In **Path**, click **Set Path** and choose the folder `docker/camera-timeline`, not `data`.
4. In **Source**, choose **Create docker-compose.yml**.
5. Paste this in the box:

```yaml
services:
  camera-timeline:
    image: ghcr.io/candidotsa/camera-timeline:latest
    container_name: camera-timeline
    restart: unless-stopped
    ports:
      - "8099:8099"
    environment:
      TZ: Europe/Lisbon
    volumes:
      - ./data:/data
      - /volume1/cameras:/media/copies
    depends_on:
      - go2rtc

  go2rtc:
    image: alexxit/go2rtc:1.11.0
    container_name: camera-timeline-go2rtc
    restart: unless-stopped
```

6. There are only two things to check:
   - **The time zone**, in `TZ`. It has to be the one of the cameras, such as `Europe/London` or
     `America/New_York`.
   - **The folder of the copies**, in `/volume1/cameras`. If yours is on another volume or has another
     name, change only the part before the colon, such as `/volume2/videos:/media/copies`.
7. Click **Next**. If it asks about a **web portal**, leave it off and go on.
8. Check that the project starts once it is created, and click **Done**.
9. The NAS downloads the images, which may take some minutes. At the end it should say `Exit Code: 0`,
   and `camera-timeline` has a green dot in **Project**.

## 6. Sign in and try it

1. In the browser, open `http://ADDRESS-OF-THE-NAS:8099`, such as `http://192.168.1.10:8099`.
2. Sign in with the name and password that you wrote in `users`.
3. The first time, the app needs some minutes to read the cards. The cameras are at the top, and the
   recordings are blue on the timeline.
4. Drag the timeline to any time and click play.
5. Click **Live** to see the camera now. The ones with a motor show arrows.
6. After some minutes, open the folder `cameras` in File Station: videos should start to appear, in a
   folder for each camera. On the timeline, what is copied has a green line under it.

**On the phone:** open the same address in the browser, on the Wi-Fi of your home, and use **Add to Home
screen** in the menu of the browser.

## 7. Watch away from home

**Do not open port 8099 in your router.** A VPN is the simplest safe way. With Tailscale, which is free
for personal use:

1. In **Package Center**, install **Tailscale**, open it, and sign up or sign in.
2. Install the **Tailscale** app on the phone and sign in with the same account.
3. In the app on the phone, look for the address of the NAS, which starts with `100.`
4. With Tailscale on, open `http://100.x.y.z:8099` on the phone.

## 8. Turn on the microphone (HTTPS)

Only needed to **talk through the camera**: browsers do not give the microphone to pages without HTTPS.
Everything else works without this.

1. The NAS needs a name with a certificate. If you have none, create it in **Control Panel > External
   Access > DDNS > Add**, with **Synology** as the provider, and accept the Let's Encrypt certificate.
   You get a name such as `myhome.synology.me`.
2. Open **Control Panel > Login Portal > Advanced > Reverse Proxy** and click **Create**.
3. Fill in:

   | | Source | Destination |
   |---|---|---|
   | Protocol | HTTPS | HTTP |
   | Hostname | the name of step 1 | `localhost` |
   | Port | `8098` | `8099` |

4. Open the tab **Custom Header**, click **Create > WebSocket** and save. Without it there is no live
   picture.
5. Open `https://myhome.synology.me:8098`. If it does not open at home, your router does not let that
   name be used from inside the network.

If you open this port in the router, anybody on the internet reaches the sign-in page: use long
passwords. With a VPN you do not need to open it.

## 9. Change and update

**Change cameras or people:** edit `config.yaml` on your computer and upload it again to
`docker/camera-timeline/data`, over the old one. The app notices in seconds and starts again by itself.
If there is an error in the file, it goes on with the previous configuration.

**Update the app:**

1. In Container Manager, open **Image**. When there is a new version, **Update available** appears next
   to `ghcr.io/candidotsa/camera-timeline`.
2. Click it and confirm. The configuration, the list and the videos stay as they were.

**Remove it:** in **Project**, choose `camera-timeline`, then **Action > Stop** and **Action > Delete**.
The copied videos stay in the folder `cameras` until you delete them.

## If it does not work

Most answers are in the log: **Container Manager > Container > camera-timeline > Log**.

| What happens | What to do |
|---|---|
| The project fails with `Bind mount failed` | One of the folders of step 3 does not exist, or its name is not the same as in the text of the project. Create it and use **Action > Build** |
| The project fails with `port is already allocated` | Another program uses port 8099. Change it to `"8100:8099"` and open it with `:8100` |
| The project fails with `denied` or `unauthorized` | The image cannot be reached. Tell us in the [issues](https://github.com/candidotsa/ha-camera-timeline/issues) |
| The page does not open | See whether the dot is green in **Project**. If you use the firewall of DSM, allow port 8099 in your home network |
| "Nobody can sign in yet" | `config.yaml` is not in the folder `data`, it is called `config.yaml.txt`, or the password has fewer than 8 characters |
| The log says `has a problem: line 7` | There is an error in that line or the one above: usually a Tab, lines that are not aligned, or a missing quote |
| "Too many attempts" | Wait for as long as the page says. After four wrong ones, each attempt waits longer |
| "The camera rejected the username or password" | Try the same ones on the page of the camera |
| "The camera is not responding" | See whether its page opens in the browser, whether the address has changed, and whether `port` is missing |
| "No live view" | Turn on RTSP in the camera. If it only fails over HTTPS, the **WebSocket** of step 8 is missing |
| The times are wrong | `TZ` in the project and the time zone of the camera have to be the same |
| There are no copies | Wait some minutes: the app copies slowly, and stops while somebody watches that camera |
| The Yi cameras have no motion marks | This is normal without Home Assistant: they do not say it in their recordings |

When you ask for help, add the log, but **never `config.yaml`**: it has the passwords.
