# Chill Editor
**Chill Editor** or basically **Chill**, is a minimalist line-based editor built in Python. Inspired from old unix/linux editor called *ed*. Chill Editor designated as a "modernized" version of *ed* and has more intuitive editing experience for Linux users and WSLs.

## Features
**Chill Editor** used modes, like usual text editor in unix or linux like *vim* or *ex*. In Chill Editor has two modes, which is **COMMAND MODE** and **WRITE MODE**.
If you want to use Chill Editor, you must knowing commands of Chill. The Commands was:
  - `i` for Inserting Text (turns you into WRITE MODE).
  - `a` for Appending Text (adds or insert lines at specific line number, e.g. `a1`).
  - `c` for Changing Text for change/edit an existing line (e.g., `c1`)
  - `w` for Write (or save the file that you write in WRITE MODE)
  - `ls` for Listing all lines, or view specific line (e.g., `ls2`)
  - `dl` for Delete a specific line (e.g., `dl1`)
  - `da` for Delete lines (clear document)
  - `w <filename>` for Save the File.
  - `qw <filename>` for Save and Exit.
  - `q` for Quitting from Chill.
  - `qq` Force quit without saving anything.

## How to Run
Make sure you have at least Python 3 installed on your Linux / WSL environment, then run:

```bash
python3 chill.py


