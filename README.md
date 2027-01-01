# Soap 
Soap is an open source tool that removes profanity from videos with the help of an SRT subtitle file. It replaces profanity in the subtitles with `********` and silences the audio at those timestamps. You can add more words to `config/profanity.txt`.

This is a personal project that I started a few months ago because I was tired of all the swearing in movies. More and more good movies are completed ruined by language. There are a few paid services out there that do just that, but I wanted something I could run on my own network and save onto my Plex server.

This is a labor of love. I will be maintaining this for as long as I can. I plan on expanding this into a web app for our terminal shy friends.

# Requirements
- Python 3.10 or newer
- `ffmpeg` installed on your system
- A video file with an audio track
- An SRT subtitle file for the same video

# Compatibility
This is a crossplatform solution. I wrote this app on a Mac, and tested on Linux. Windows is next on the list, but it should work just fine. If you use Windows, escape your backslashes in file paths, or use forward slashes. For example: `python main.py --pathToVideo "c:\\path\\to\\your\\video.mp4" --pathToSrt "c:\\path\\to\\your\\srtFile.srt"`.

# How to install
```
# Install preReqs 
# WINDOWS
# See https://chocolatey.org/install how to install chocolatey
choco install ffmpeg
choco install python

# MAC
# See https://brew.sh how to install brew
brew install ffmpeg
brew install python

# Debian based distros
# For all other distros and OS's you just need python3.11 and FFMPEG
sudo apt update && sudo apt upgrade -y
sudo apt install ffmpeg
sudo apt install python3.11

# Clone the repo
git clone https://github.com/mcscwizzy/soap.git

# CD into directory
cd ./soap

# install required Python libraries
pip install -r requirements.txt
```

# How to use
Soap has two ways to run: an interactive interface in the terminal, and a command line. Both do the same work.

## Interactive interface
Start it with no arguments, or with `--tui`:
```
python main.py
```

Then follow these steps:

1. Type or paste the video path in the **Video file** row, or click **Browse**.
2. Type or paste the subtitle path in the **SRT subtitle file** row, or click **Browse**.
3. Check the **Output** line. It shows where the clean files will be saved.
4. Click **Process**.
5. Wait. The log shows each step. The status line shows `Done` and the output paths when it finishes.

In the file browser:
- Folders and only the file type you need are shown.
- Click a folder to open it. Click a file to choose it.
- You can also type a folder or file path in the input and press Enter.
- Press `Esc` or click **Cancel** to close the browser.

Keys: `Esc` closes the file browser. `Ctrl+Q` quits the app. The controls lock while a file is processing.

The interface reports missing files, wrong file types, and processing errors. The log panel shows each step.

## Command line
```
python main.py --pathToVideo /path/to/your/video.mp4 --pathToSrt /path/to/your/srtFile.srt
```
- Both flags are required. If you give only one, Soap shows an error.
- Put quotes around paths that contain spaces.
- Soap checks that both files exist before it starts.
- For information about all flags, run `python main.py --help`.

## Output files
Clean files are written next to the source files. Existing clean files are overwritten.

| Input file | Output file |
| --- | --- |
| `/folder/video.mp4` | `/folder/video-clean.mp4` |
| `/folder/video.srt` | `/folder/video-clean.srt` |

- Soap does not change the original files.
- The clean video keeps the original video stream without re-encoding. Only the audio is encoded again.
- The clean SRT has `********` in place of each matched word.

## What gets muted
Soap first masks profanity in the subtitle text. Then it mutes the audio for the full time range of each subtitle entry that contains `********`. If the SRT timestamps are wrong, the audio mute will be in the wrong place.

# Changing the word list
The word list is in `config/profanity.txt`. Put one word per line.

- Matching ignores upper and lower case.
- Matching finds whole words only. For example, `ass` does not match `class`.
- To change the list, add or remove words and save the file, then run Soap again.
- Add each form of a word that you want to cover. For example, add `assholes` if you want to cover it. `asshole` does not match `assholes`.

# How it processes the video
Soap uses a single `ffmpeg` pass. The video stream is copied without re-encoding, so only the audio is encoded again. The time it takes depends mostly on the length of the video and on your disk and CPU. It is much faster than encoding the whole video again. The interactive interface keeps running while the file is processed.

# Run the tests
```
pip install pytest
pytest
```
