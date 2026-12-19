import os
import sys
import select
import platform

# Operating system detection
IS_WINDOWS = platform.system() == "Windows"

if IS_WINDOWS:
    import msvcrt
else:
    import termios
    import tty


def clear_screen():
    """Clear the terminal screen cleanly across platforms."""
    if IS_WINDOWS:
        os.system('cls')
    else:
        sys.stdout.write("\033[2J\033[H\033[3J")
        sys.stdout.flush()


def _read_escape_token(fd):
    """Read escape sequence after initial 0x1b byte on POSIX/WSL."""
    r1, _, _ = select.select([fd], [], [], 0.25)
    if not r1:
        return 'ESC'

    b1 = sys.stdin.buffer.raw.read(1)
    if not b1:
        return 'ESC'

    ch1 = b1.decode('latin-1', errors='ignore')
    if ch1 in ('[', 'O'):
        r2, _, _ = select.select([fd], [], [], 0.25)
        if not r2:
            return 'IGNORE'

        b2 = sys.stdin.buffer.raw.read(1)
        if not b2:
            return 'IGNORE'

        ch2 = b2.decode('latin-1', errors='ignore')
        mapping = {
            'A': 'UP',
            'B': 'DOWN',
            'C': 'RIGHT',
            'D': 'LEFT',
        }
        if ch2 in mapping:
            return mapping[ch2]

        # Drain longer CSI sequences (e.g., \x1b[1;5A or \x1b[3~) so trailing bytes don't leak
        if ch2.isdigit() or ch2 == ';':
            while True:
                rm, _, _ = select.select([fd], [], [], 0.08)
                if not rm:
                    break
                bt = sys.stdin.buffer.raw.read(1)
                if not bt:
                    break
                cht = bt.decode('latin-1', errors='ignore')
                if cht.isalpha() or cht == '~':
                    break
        return 'IGNORE'

    return 'IGNORE'


def get_key():
    """Return normalized key tokens ('ESC', 'LEFT', 'RIGHT', 'UP', 'DOWN', 'BACKSPACE', 'ENTER') or a char."""
    if IS_WINDOWS:
        if not msvcrt.kbhit():
            return ''
        b = msvcrt.getch()
        if b in (b'\x00', b'\xe0'):
            if msvcrt.kbhit():
                b2 = msvcrt.getch()
                win_map = {
                    b'H': 'UP',
                    b'P': 'DOWN',
                    b'K': 'LEFT',
                    b'M': 'RIGHT',
                }
                return win_map.get(b2, 'IGNORE')
            return 'IGNORE'
        if b == b'\x1b':
            return 'ESC'
        if b in (b'\r', b'\n'):
            return 'ENTER'
        if b in (b'\x08', b'\x7f'):
            return 'BACKSPACE'
        try:
            return b.decode('utf-8')
        except UnicodeDecodeError:
            return ''
    else:
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            b = sys.stdin.buffer.raw.read(1)
            if not b:
                return ''
            if b == b'\x1b':
                return _read_escape_token(fd)
            if b in (b'\r', b'\n'):
                return 'ENTER'
            if b in (b'\x7f', b'\x08'):
                return 'BACKSPACE'
            try:
                return b.decode('utf-8')
            except UnicodeDecodeError:
                return ''
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def _render_line(prompt_prefix, buf, cursor_pos):
    """Redraw current line cleanly and place terminal cursor at cursor_pos."""
    text = "".join(buf)
    col = len(prompt_prefix) + cursor_pos + 1
    sys.stdout.write(f"\r\033[K{prompt_prefix}{text}\033[{col}G")
    sys.stdout.flush()


def _edit_line_session(prompt_prefix, initial_text="", cursor_pos=None, allow_up_down=False, finish_keys=('ESC',)):
    """Interactive single-line editor returning (action, final_text, new_cursor_pos)."""
    buf = list(initial_text)
    if cursor_pos is None:
        cursor_pos = len(buf)
    else:
        cursor_pos = max(0, min(cursor_pos, len(buf)))

    _render_line(prompt_prefix, buf, cursor_pos)

    while True:
        key = get_key()
        if not key or key == 'IGNORE':
            continue

        if key in finish_keys:
            return key, "".join(buf), cursor_pos

        if key == 'LEFT':
            if cursor_pos > 0:
                cursor_pos -= 1
                _render_line(prompt_prefix, buf, cursor_pos)

        elif key == 'RIGHT':
            if cursor_pos < len(buf):
                cursor_pos += 1
                _render_line(prompt_prefix, buf, cursor_pos)

        elif key in ('UP', 'DOWN'):
            if allow_up_down:
                return key, "".join(buf), cursor_pos

        elif key == 'BACKSPACE':
            if cursor_pos > 0:
                buf.pop(cursor_pos - 1)
                cursor_pos -= 1
                _render_line(prompt_prefix, buf, cursor_pos)

        elif len(key) == 1 and key.isprintable():
            buf.insert(cursor_pos, key)
            cursor_pos += 1
            _render_line(prompt_prefix, buf, cursor_pos)


def parse_single_line(arg, total_lines, usage_msg, allow_end_plus_one=False):
    """Parse a 1-based single line number string into a 0-based index or return an error message."""
    clean_arg = arg.strip()
    if not clean_arg or not clean_arg.isdigit():
        return None, usage_msg

    line_num = int(clean_arg)
    max_allowed = total_lines + 1 if allow_end_plus_one else total_lines
    if line_num < 1 or line_num > max_allowed:
        return None, f"Line number out of range. Current total lines: {total_lines}."

    return line_num - 1, None


def parse_range(range_str, total_lines):
    """Parse 'start-end' into (start, end) 1-based line numbers or return an error message."""
    if "-" not in range_str:
        return None, "Invalid range format. Use start-end (e.g., 2-5)."

    parts = range_str.split("-", 1)
    left, right = parts[0].strip(), parts[1].strip()

    if not (left.isdigit() and right.isdigit()):
        return None, "Invalid range format. Use numbers like 2-5."

    start = int(left)
    end = int(right)

    if start < 1 or end > total_lines:
        return None, f"Line number out of range. Current total lines: {total_lines}."
    if start > end:
        return None, "Invalid range: start line cannot be greater than end line."

    return (start, end), None


def parse_line_pair(parts, total_lines, usage_msg):
    """Parse two 1-based line numbers from ['cmd', 'a', 'b'] into (a, b) or return an error message."""
    if len(parts) != 3 or not (parts[1].isdigit() and parts[2].isdigit()):
        return None, usage_msg

    first = int(parts[1])
    second = int(parts[2])

    if not (1 <= first <= total_lines and 1 <= second <= total_lines):
        return None, f"Line number out of range. Current total lines: {total_lines}."

    return (first, second), None


def print_help():
    """Display Chill Editor command help."""
    print("--- Chill Editor Help ---")
    print("  i                                      - Enter Write Mode (arrows move/edit, ESC to exit)")
    print("  a / a<num>                             - Append text at end or before line <num> (e.g., a1 or a 1)")
    print("  c<num>                                 - Change/edit an existing line (e.g., c1 or c 1)")
    print("  ls / ls<num>                           - List all lines, a line, or a range (e.g., ls 1-5)")
    print("  dl<num> / dl <r>                       - Delete a line or range of lines (e.g., dl1 or dl 2-5)")
    print("  da                                     - Delete all lines")
    print("  cp<num>                                - Duplicate a line below itself (e.g., cp1 or cp 1)")
    print("  f <word>                               - Search for matching text in the document")
    print("  rep <old>/<new>                        - Replace old text with new text")
    print("  u / r                                  - Undo or redo the last change")
    print("  st/stl/stw/stc                         - Show document statistics (all, lines, words, chars)")
    print("  w / w <file>                           - Quick save active file, or save to <file>")
    print("  ld <file>                              - Load a file")
    print("  qw <file>                              - Save to <file> and exit")
    print("  clear                                  - Clear screen view without losing document")
    print("  q / qq                                 - Quit (with unsaved check) or force quit")
    print("  info                                   - Show file, save status, and line count info")
    print("  mv <from> <to> / <start>-<end> <to>    - Move a line to another position (e.g., mv 5 2 or mv 4-5 9)")
    print("  j <start> <end>                        - Combine consecutive lines into one (e.g., j 2 4 or j 2-4)")
    print("  cb                                     - Clear the buffer")
    print("  ? or help                              - Show this help menu")

def main():
    clear_screen()
    lines = []
    undo_stack = []
    redo_stack = []
    last_saved_lines = list(lines)
    last_saved_file = None

    if len(sys.argv) > 2:
        print("Note: Extra arguments ignored. Usage: python chill.py [filename]")

    if len(sys.argv) >= 2:
        filepath = sys.argv[1]
        if os.path.exists(filepath):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    lines = [line.rstrip('\r\n') for line in f.readlines()]
                last_saved_lines = list(lines)
                last_saved_file = filepath
                print(f"Loaded {filepath} ({len(lines)} lines).")
            except Exception as e:
                print(f"Failed to load '{filepath}': {e}")
        else:
            last_saved_file = filepath
            print(f"New buffer for '{filepath}' (file does not exist yet; use 'w' to create).")

    def has_unsaved_changes():
        return lines != last_saved_lines

    def save_to_file(filepath):
        nonlocal last_saved_lines, last_saved_file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("\n".join(lines) + ("\n" if lines else ""))
        last_saved_lines = list(lines)
        last_saved_file = filepath

    def save_state():
        undo_stack.append(list(lines))
        redo_stack.clear()

    print("--- Chill Editor v0.22.0 ---")
    print("Type 'i' to write, '?' for help menu, 'st' for statistics, 'q' to quit.")

    while True:
        try:
            cmd = input("chill> ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nUse 'q' or 'qw' to quit.")
            continue

        if not cmd:
            continue

        if cmd == 'q':
            if has_unsaved_changes():
                print("Warning: You have unsaved changes!")
                choice = input("Save before quitting? [s]save / [d]iscard / [c]ancel: ").strip().lower()
                if choice == 's':
                    target_file = last_saved_file or input("Enter filename to save: ").strip()
                    if target_file:
                        try:
                            save_to_file(target_file)
                            print(f"Saved to {target_file}. Exiting Chill...")
                            break
                        except Exception as e:
                            print(f"Failed to save: {e}. Stayed in Command Mode.")
                            continue
                    else:
                        print("Filename cannot be empty. Stayed in Command Mode.")
                        continue
                elif choice == 'd':
                    print("Discarding unsaved changes. Exiting Chill...")
                    break
                else:
                    print("Quit cancelled.")
                    continue
            print("Exiting Chill...")
            break

        elif cmd == 'qq':
            print("Force quitting without saving.")
            break

        elif cmd == 'u':
            if undo_stack:
                redo_stack.append(list(lines))
                lines = undo_stack.pop()
                print("Undo successful.")
            else:
                print("Nothing to undo.")

        elif cmd == 'r':
            if redo_stack:
                undo_stack.append(list(lines))
                lines = redo_stack.pop()
                print("Redo successful.")
            else:
                print("Nothing to redo.")

        elif cmd in ('st', 'stl', 'stw', 'stc'):
            if not lines:
                print("Document is empty (0 lines, 0 words, 0 characters).")
            else:
                total_lines = len(lines)
                full_text = "\n".join(lines)
                total_words = len(full_text.split())
                total_chars = len(full_text)

                if cmd == 'st':
                    print("--- Document Statistics ---")
                    print(f"  Lines      : {total_lines}")
                    print(f"  Words      : {total_words}")
                    print(f"  Characters : {total_chars}")
                elif cmd == 'stl':
                    print(f"Total Lines      : {total_lines}")
                elif cmd == 'stw':
                    print(f"Total Words      : {total_words}")
                elif cmd == 'stc':
                    print(f"Total Characters : {total_chars}")

        elif cmd == 'i':
            print("--- [WRITE MODE] Arrows: move/edit lines | ESC: Command Mode ---")
            work_lines = list(lines) + [""]
            cur_line_idx = len(work_lines) - 1
            saved_col = len(work_lines[cur_line_idx])

            while True:
                prompt = f"{cur_line_idx + 1} | "
                action, text, pos = _edit_line_session(
                    prompt,
                    initial_text=work_lines[cur_line_idx],
                    cursor_pos=saved_col,
                    allow_up_down=True,
                    finish_keys=('ESC', 'ENTER'),
                )
                work_lines[cur_line_idx] = text

                if action == 'ESC':
                    final_lines = list(work_lines)
                    if final_lines and final_lines[-1] == "":
                        final_lines.pop()
                    print("\n--- [COMMAND MODE] ---")
                    if final_lines != lines:
                        save_state()
                        lines = final_lines
                    break

                elif action == 'UP':
                    if cur_line_idx > 0:
                        cur_line_idx -= 1
                        saved_col = min(pos, len(work_lines[cur_line_idx]))
                        print()
                    else:
                        saved_col = pos

                elif action == 'DOWN':
                    if cur_line_idx < len(work_lines) - 1:
                        cur_line_idx += 1
                        saved_col = min(pos, len(work_lines[cur_line_idx]))
                        print()
                    else:
                        saved_col = pos

                elif action == 'ENTER':
                    cur_line_idx += 1
                    if cur_line_idx >= len(work_lines):
                        work_lines.append("")
                    saved_col = len(work_lines[cur_line_idx])
                    print()

        elif cmd == 'a' or cmd.startswith('a ') or (cmd.startswith('a') and cmd[1:].isdigit()):
            arg = cmd[1:].strip()
            if not arg:
                print("--- [APPEND MODE - End of File] Press ESC to return ---")
                target_idx = len(lines)
            else:
                target_idx, err = parse_single_line(
                    arg,
                    len(lines),
                    "Invalid format. Use: a or a<num> (e.g., a1 or a 1)",
                    allow_end_plus_one=True,
                )
                if err:
                    print(err)
                    continue
                print(f"--- [APPEND MODE - Line {target_idx + 1}] Press ESC to return ---")

            while True:
                line_num = target_idx + 1 if target_idx < len(lines) else len(lines) + 1
                action, text, _ = _edit_line_session(
                    f"{line_num} | ",
                    initial_text="",
                    cursor_pos=0,
                    allow_up_down=False,
                    finish_keys=('ESC', 'ENTER'),
                )

                if action == 'ESC':
                    print("\n--- [COMMAND MODE] ---")
                    if text:
                        save_state()
                        if target_idx >= len(lines):
                            lines.append(text)
                        else:
                            lines.insert(target_idx, text)
                    break

                elif action == 'ENTER':
                    save_state()
                    if target_idx >= len(lines):
                        lines.append(text)
                    else:
                        lines.insert(target_idx, text)
                    target_idx += 1
                    print()

        elif cmd == 'da':
            if lines:
                save_state()
                lines.clear()
                print("All lines deleted.")
            else:
                print("Document is already empty.")

        elif cmd.startswith('dl'):
            arg = cmd[2:].strip()
            if not arg:
                print("Invalid format. Use: dl<num> or dl <start>-<end> (e.g., dl1 or dl 2-5)")
            elif "-" in arg:
                parsed, err = parse_range(arg, len(lines))
                if err:
                    print(err)
                else:
                    start, end = parsed
                    save_state()
                    for idx in range(end - 1, start - 2, -1):
                        lines.pop(idx)
                    print(f"Deleted lines {start}-{end}.")
            else:
                target_idx, err = parse_single_line(
                    arg,
                    len(lines),
                    "Invalid format. Use: dl<num> or dl <start>-<end> (e.g., dl1 or dl 2-5)",
                )
                if err:
                    print(err)
                else:
                    save_state()
                    deleted_line = lines.pop(target_idx)
                    print(f"Deleted line {target_idx + 1}: '{deleted_line}'")

        elif cmd == 'w':
            if last_saved_file:
                try:
                    save_to_file(last_saved_file)
                    print(f"Saved to {last_saved_file}")
                except Exception as e:
                    print(f"Failed to save: {e}")
            else:
                print("No active filename yet. Use: w <filename>")

        elif cmd.startswith('w '):
            filename = cmd[2:].strip()
            if filename:
                try:
                    save_to_file(filename)
                    print(f"Saved to {filename}")
                except Exception as e:
                    print(f"Failed to save: {e}")
            else:
                print("Invalid format. Use: w <filename>")

        elif cmd.startswith('qw '):
            filename = cmd[3:].strip()
            if filename:
                try:
                    save_to_file(filename)
                    print(f"Saved to {filename}. Exiting...")
                    break
                except Exception as e:
                    print(f"Failed to save: {e}")
            else:
                print("Invalid format. Use: qw <filename>")

        elif cmd.startswith('ld '):
            filename = cmd[3:].strip()
            if filename:
                try:
                    with open(filename, 'r', encoding='utf-8') as f:
                        new_lines = [line.rstrip('\r\n') for line in f.readlines()]
                    save_state()
                    lines = new_lines
                    last_saved_lines = list(lines)
                    last_saved_file = filename
                    print(f"Loaded {filename} ({len(lines)} lines).")
                except FileNotFoundError:
                    print(f"File '{filename}' not found.")
                except Exception as e:
                    print(f"Failed to load file: {e}")
            else:
                print("Invalid format. Use: ld <filename>")

        elif cmd.startswith('ls'):
            arg = cmd[2:].strip()
            if not lines:
                print("(Empty)")
            elif not arg:
                for idx, line in enumerate(lines, 1):
                    print(f"{idx}: {line}")
            elif "-" in arg:
                parsed, err = parse_range(arg, len(lines))
                if err:
                    print(err)
                else:
                    start, end = parsed
                    for idx in range(start, end + 1):
                        print(f"{idx}: {lines[idx - 1]}")
            else:
                target_idx, err = parse_single_line(
                    arg,
                    len(lines),
                    "Invalid format. Use: ls, ls<num>, or ls <start>-<end> (e.g., ls1 or ls 1-5)",
                )
                if err:
                    print(err)
                else:
                    print(f"{target_idx + 1}: {lines[target_idx]}")

        elif cmd == 'clear':
            clear_screen()

        elif cmd.startswith('cp'):
            arg = cmd[2:].strip()
            target_idx, err = parse_single_line(
                arg,
                len(lines),
                "Invalid format. Use: cp<num> or cp <num> (e.g., cp1 or cp 1)",
            )
            if err:
                print(err)
            else:
                save_state()
                lines.insert(target_idx + 1, lines[target_idx])
                print(f"Duplicated line {target_idx + 1} to line {target_idx + 2}.")

        elif cmd == 'c' or cmd.startswith('c ') or (cmd.startswith('c') and cmd[1:].isdigit()):
            arg = cmd[1:].strip()
            target_idx, err = parse_single_line(
                arg,
                len(lines),
                "Invalid format. Use: c<num> or c <num> (e.g., c1 or c 1)",
            )
            if err:
                print(err)
            else:
                print(f"--- [CHANGE LINE {target_idx + 1}] Original: {lines[target_idx]} ---")
                print("Arrows: move cursor | Type/Backspace: edit | ENTER or ESC: finish")
                _, new_text, _ = _edit_line_session(
                    ">>> ",
                    initial_text=lines[target_idx],
                    cursor_pos=len(lines[target_idx]),
                    allow_up_down=False,
                    finish_keys=('ESC', 'ENTER'),
                )
                print("\n--- [COMMAND MODE] ---")
                if new_text != lines[target_idx]:
                    save_state()
                    lines[target_idx] = new_text
                    print(f"Line {target_idx + 1} updated.")
                else:
                    print("No changes made.")

        elif cmd in ('?', 'help'):
            print_help()

        elif cmd.startswith("f ") or cmd == "f":
            keyword = cmd[1:].strip()
            if not keyword:
                print("Invalid format. Use: f <word>")
            else:
                found = False
                for idx, line in enumerate(lines, 1):
                    if keyword in line:
                        print(f"[{idx}] {line}")
                        found = True
                if not found:
                    print(f"Word '{keyword}' not found.")

        elif cmd.startswith("rep "):
            payload = cmd[4:]
            if "/" not in payload:
                print("Invalid format. Use: rep <old>/<new>")
            else:
                old_text, new_text = payload.split("/", 1)
                if not old_text:
                    print("Old text cannot be empty.")
                else:
                    replaced_count = 0
                    updated_lines = []
                    for line in lines:
                        count = line.count(old_text)
                        if count > 0:
                            replaced_count += count
                            updated_lines.append(line.replace(old_text, new_text))
                        else:
                            updated_lines.append(line)

                    if replaced_count > 0:
                        save_state()
                        lines = updated_lines
                        print(f"Replaced {replaced_count} occurrence(s) of '{old_text}' with '{new_text}'.")
                    else:
                        print(f"'{old_text}' not found.")

        elif cmd == 'info':
            file_label = last_saved_file if last_saved_file else "[untitled]"
            save_status = "unsaved changes" if has_unsaved_changes() else "saved"
            print("--- Document Info ---")
            print(f"  File    : {file_label}")
            print(f"  Status  : {save_status}")
            print(f"  Lines   : {len(lines)}")

        elif cmd == 'mv' or cmd.startswith("mv "):
            parts = cmd.split()
            if len(parts) == 3 and "-" in parts[1]:
                rng, err = parse_range(parts[1], len(lines))
                if err:
                    print(err)
                    continue
                if not parts[2].isdigit():
                    print("Invalid format. Use: mv <from> <to> or mv <start>-<end> <to> (e.g., mv 5 2 or mv 2-4 7)")
                to_line = int(parts[2])
                if not (1 <= to_line <= len(lines)):
                    print(f"Line number out of range. Current total lines: {len(lines)}.")
                    continue

                start_line, end_line = rng
                if start_line <= to_line <= end_line:
                    print(f"Target line {to_line} is already inside range {start_line}_{end_line}.")

                save_state()
                block = lines[start_line - 1:end_line]
                del lines[start_line - 1:end_line]
                insert_idx = (to_line - 1 - len(block)) if to_line > end_line else (to_line - 1)
                lines[insert_idx:insert_idx] = block
                print(f"Moved lines {start_line}-{end_line} to position {to_line}.")
            else:
                parsed, err = parse_line_pair(
                    parts,
                    len(lines),
                    "Invalid format. use: mv <from> <to> or mv <start>-<end> <to> (e.g., mv 6 1 or mv 1-9 4)"
                )
                if err:
                    print(err)
                else:
                    from_line, to_line = parsed
                    if from_line == to_line:
                        print(f"Line {from_line} is already at position {to_line}.")
                    else:
                        save_state()
                        moved_line = lines.pop(from_line - 1)
                        lines.insert(to_line - 1, moved_line)
                        print(f"Moved line {from_line} to line {to_line}.")


        elif cmd == 'j' or cmd.startswith('j '):
            arg = cmd[1:].strip()
            if "-" in arg and len(arg.split()) == 1:
                parsed, err = parse_range(arg, len(lines))
            else:
                parsed, err = parse_line_pair(
                    cmd.split(),
                    len(lines),
                    "Invalid format. Use: j <start> <end> or j <start>-<end> (e.g., j 2 4)",
                )

            if err:
                print(err)
            else:
                start_line, end_line = parsed
                if start_line > end_line:
                    print("Invalid range: start line cannot be greater than end line.")
                elif start_line == end_line:
                    print("Only one row selected. Nothing merged.")
                else:
                    save_state()
                    merged = " ".join(lines[start_line - 1: end_line])
                    lines[start_line - 1: end_line] = [merged]
                    print(f"Merged lines {start_line} to {end_line}.")

        elif cmd == 'cb':
            if lines:
                save_state()
                lines.clear()
                print("Buffer cleared.")
            else:
                print("Buffer already empty.")

        else:
            print(f"Unknown command: '{cmd}'")


if __name__ == "__main__":
    main()
