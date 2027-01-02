# Changelog

## 0.4.1

- The timeline no longer stops at midnight: dragging, −10 / +10 and the motion buttons go on to the
  day before or after, and the date changes by itself. Midnight is marked with the date
- A video that the camera has already deleted says "Nothing recorded at this time" instead of
  "The app isn't responding"

## 0.4.0

- A version without Home Assistant, in a Docker container with its own sign-in, such as on a
  Synology NAS: see the `docker` folder. Nothing changes in Home Assistant

## 0.3.3

- "Nothing recorded at this time" near the present: the last minute or two is not in the list yet,
  and each camera has its own delay. The newest video is shown instead, also when changing camera
- A message about a missing video goes away by itself when the video arrives
- New videos appear sooner: each camera is asked just after its next video is ready

## 0.3.2

- Clearer English in the page, the option descriptions and the documentation, and a few fixes to
  the Portuguese translation
- The sound button showed the voice error as its tooltip ("The recording of your voice could not
  be used")
- README in Portuguese

## 0.3.1

- Gentler copies: at full speed some cameras stopped answering, or lost the picture for a moment.
  The videos are now copied in pieces, with a rest between them that is longer for a slow camera
- `copy`, for each camera: all its videos, only those with movement (Dafang), or none
- A copy that is being made stops at once when somebody opens a video of that camera

## 0.3.0

- Live: arrows to move the cameras that have a motor, and a button to talk (hold it, talk, let go)
- The corner of the picture says whether a recording comes from the card or from the copy, and a
  green line under the timeline shows what has been copied

## 0.2.1

- `max_hours`: keep the copies for some hours, to try them on the disk of Home Assistant. The app
  creates the folder there and always leaves at least 5 GB free
- Videos that had been copied did not open after the copies were turned off

## 0.2.0

- Users: choose which cameras each person sees. The administrators see all of them, and the app is
  now in the sidebar of everybody
- Quality: Auto, High and Low, for mobile data
- The size of the picture is in the corner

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
