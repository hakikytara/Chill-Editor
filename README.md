# Chill Editor
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)
![Windows](https://img.shields.io/badge/Windows-0078D6?style=for-the-badge&logo=windows&logoColor=white)
![Git](https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white)

<div align="center">
  
![Chill Editor Logo](chill-logo.png)
  
</div>

**Chill Editor** or basically **Chill**, is a minimalist line-based editor built in Python. Inspired from old unix/linux editor called *ed*. Chill Editor designated as a "modernized" version of *ed* and has more intuitive editing experience for Linux, WSL, and Windows users.

## Features
**Chill Editor** used modes, like usual text editor in unix or linux like *vim* or *ex*. In Chill Editor, it has two modes, which is **COMMAND MODE** and **WRITE MODE**.
If you want to use Chill Editor, you must knowing commands of Chill. The Commands was:
  - `i` for Inserting Text (turns you into WRITE MODE).
  - `a` for Appending Text (adds or insert lines at specific line number, e.g. `a1`).
  - `c` for Changing Text for change/edit an existing line (e.g., `c1`)
  - `j` for combining consecutive line into one line (e.g., `j 2 4`)
  - `w` for Write (or save the file that you write in WRITE MODE)
  - `ls` for Listing all lines, or view specific line or view a wide-range number (e.g., `ls2`, `ls 2-5`)
  - `dl` for Delete a specific line or wide-range number (e.g., `dl1`, `dl 1-3`)
  - `da` for Delete lines (clear document)
  - `w <filename>` or `w` for Save the File (the `w` only command is for already loaded file and it's for fast-save).
  - `qw <filename>` for Save and Exit.
  - `q` for Quitting from Chill.
  - `qq` Force quit without saving anything.
  - `f <word>` Search the word that you write (e.g, `f world`)
  - `u` for undo what you write.
  - `r` for redo what you write.
  - `st/stl/stw/stc` show document statistics (all, lines, words, chars)
  - `ld <file>` for load the file.
  - `rep <old>/<new>` for change the old word to new word (e.g., rep hello/Hello)
  - `cp<num>` for duplicate line below itself (e.g., cp1 or cp 1)
  - `clear` for clearing the view of Chill without losing document.
  - `info` for showing file, save status, and line information.
  - `mv <from> <to>` or 'mv <start>-<end> <to>` Move a line to another position (e.g., mv 5 2 or mv 6-7 1)
  - `?` or `help` for showing Chill Editor Help Commands.
  - `cb` for clear the buffer
 
## How to Run (Linux)
Now Linux is more easy, because it has binary file that added on Releases, you can install the binaries (the chill file python binary file is included in every releases) and no more `git clone`. But if you want classic method, you need Python 3 and Git on your Linux or WSL, follow these simple steps:

1. **Clone the repository:**
   ```bash
   git clone https://github.com/hakikytara/Chill-Editor.git

2. **Navigate into the project directory:**
   ```bash
   cd Chill-Editor

3. **Then Run the editor using Python 3**
   ```bash
   python3 chill.py

## How to Run (Windows)
Windows still using classic methods, which is `git clone` because the chill python binary file is for linux. Make sure in you PowerShell or CMD has Python installed (or your windows has Python) and Git, follow these simple steps:

1. **Clone the repository:**
   ```cmd
   git clone https://github.com/hakikytara/Chill-Editor.git

2. **Navigate into the project directory:**
   ```cmd
   cd Chill-Editor

3. **Then Run the editor using Python 3:**
   ```cmd
   python chill.py
   
And voila, you can use Chill Editor whenever you want.

## Disclaimer
THIS TEXT EDITOR IS A TOOL, OPEN-SOURCE, AND FREE FOREVER AS THE LICENSE SAID. THIS TOOL NOR APPLICATION IS NOT FOR SALE, ALL PURCHASE OFFERS AND ATTEMPTS TO PURCHASE ARE REJECTED WITHOUT EXCEPTION.

Also Chill-Editor or Chill is an Alpha Quality or Beta Quality Software, expect some bugs or weird things that happened. The author of this project has been working a lot to fixing bugs and adding new features everyday.

&copy; Created by HakikyTara 2026.
