# Chill Editor
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Linux](https://img.shields.io/badge/Linux-FCC624?style=for-the-badge&logo=linux&logoColor=black)
![Git](https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white)

**Chill Editor** or basically **Chill**, is a minimalist line-based editor built in Python. Inspired from old unix/linux editor called *ed*. Chill Editor designated as a "modernized" version of *ed* and has more intuitive editing experience for Linux, WSL, and Windows users.

## Features
**Chill Editor** used modes, like usual text editor in unix or linux like *vim* or *ex*. In Chill Editor, it has two modes, which is **COMMAND MODE** and **WRITE MODE**.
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
  - `f <word>` Search the word that you write (e.g, `f world`)

## How to Run
Make sure you have at least Python 3 and Git installed on your Linux / WSL Environment, follow these simple steps:

1. **Clone the repository:**
   ```bash
   git clone https://github.com/hakikytara/Chill-Editor.git

2. Navigate into the project directory:
   ```bash
   cd Chill-Editor

3. Then Run the editor using Python 3:
   **For Linux / WSL:**

   ```bash
   python3 chill.py


   **For Windows / CMD:**

   ```cmd 
   python chill.py

And voila, you can use Chill Editor whenever you want.


