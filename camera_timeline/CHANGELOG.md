# Changelog

## 0.1.2

- Videos of cameras that record without sound, which no browser opened because the camera leaves an
  empty sound track in them
- When go2rtc does not know the name in `live`, the page and the log say which names it has

## 0.1.1

After the first test with real cameras:

- Cameras whose list is in another time zone: the app notices and corrects the hours. Before, their
  newest videos stopped appearing
- Videos that a browser does not accept are repaired when possible, and otherwise the page and the
  log say what they are
- The page and the log say why there is no live picture, such as a go2rtc that asks for a password
- Phones show the picture before the video plays, and not a grey circle

## 0.1.0

First version, made by AI (Claude). Tested with simulated cameras only.

- Timeline of what the cards of the cameras have, with zoom, speed and movement
- Live picture from go2rtc
- Copies to a disk of your choice, which never fills up
