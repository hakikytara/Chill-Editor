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
    # 1-based column for ANSI cursor positioning: len(prompt_prefix) + cursor_pos + 1
    col = len(prompt_prefix) + cursor_pos + 1
    sys.stdout.write(f"\r\033[K{prompt_prefix}{text}\033[{col}G")
    sys.stdout.flush()


def main():
    os.system('clear' if not IS_WINDOWS else 'cls')
    lines = []
    undo_stack = []
    redo_stack = []
    mode = 'COMMAND'

    last_saved_lines = list(lines)
    last_saved_file = None

    def has_unsaved_changes():
        return lines != last_saved_lines

    def save_to_file(filepath):
        nonlocal last_saved_lines, last_saved_file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("\n".join(lines) + "\n")
        last_saved_lines = list(lines)
        last_saved_file = filepath

    def save_state():
        undo_stack.append(list(lines))
        redo_stack.clear()

    print("--- Chill Editor v0.19.2 ---")
    print("Type 'i' to write, 'st' for statistics, 'u' to undo, 'q' to quit.")

    def parse_range(range_str, total_lines):
        if "-" not in range_str:
            return None, "Invalid range format. Use start-end (e.g., 2-5)."

        parts = range_str.split("-", 1)
        left, right = parts[0].strip(), parts[1].strip()

        if not (left.isdigit() and right.isdigit()):
            return None, "Invalid range format. Use numbers like 2-5."

        start = int(left)
        end = int(right)

        if start < 1 or end > total_lines:
            return None, f"Range out of bounds. Current total lines: {total_lines}."
        if start > end:
            return None, "Invalid range: start line cannot be greater than end line."

        return (start, end), None

    while True:
        if mode == 'COMMAND':
            try:
                cmd = input("chill> ").strip()
            except (KeyboardInterrupt, EOFError):
                print("\nUse 'q' or 'qw' to quit.")
                continue

            if cmd == 'q':
                if has_unsaved_changes():
                    print("Warning: You have unsaved changes!")
                    choice = input("Save before quitting? [s]save / [d]iscard / [c]ancel: ").strip().lower()
                    if choice == 's':
                        target_file = last_saved_file
                        if not target_file:
                            target_file = input("Enter filename to save: ").strip()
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

            elif cmd == 'st' or cmd == 'stl' or cmd == 'stw' or cmd == 'stc':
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
                mode = 'WRITE'

                # Working buffer of lines starting from existing lines + one new trailing line
                work_lines = list(lines) + [""]
                cur_line_idx = len(work_lines) - 1
                current_line = list(work_lines[cur_line_idx])
                cursor_pos = len(current_line)
                prompt = f"{cur_line_idx + 1} | "
                _render_line(prompt, current_line, cursor_pos)

                def sync_current_into_work():
                    work_lines[cur_line_idx] = "".join(current_line)

                while mode == 'WRITE':
                    key = get_key()
                    if not key or key == 'IGNORE':
                        continue

                    if key == 'ESC':
                        sync_current_into_work()
                        # Drop trailing empty line if untouched at the end
                        final_lines = list(work_lines)
                        if final_lines and final_lines[-1] == "":
                            final_lines.pop()
                        print("\n--- [COMMAND MODE] ---")
                        if final_lines != lines:
                            save_state()
                            lines = final_lines
                        mode = 'COMMAND'
                        break

                    elif key == 'LEFT':
                        if cursor_pos > 0:
                            cursor_pos -= 1
                            _render_line(prompt, current_line, cursor_pos)

                    elif key == 'RIGHT':
                        if cursor_pos < len(current_line):
                            cursor_pos += 1
                            _render_line(prompt, current_line, cursor_pos)

                    elif key == 'UP':
                        if cur_line_idx > 0:
                            sync_current_into_work()
                            cur_line_idx -= 1
                            current_line = list(work_lines[cur_line_idx])
                            cursor_pos = min(cursor_pos, len(current_line))
                            prompt = f"{cur_line_idx + 1} | "
                            print()
                            _render_line(prompt, current_line, cursor_pos)

                    elif key == 'DOWN':
                        if cur_line_idx < len(work_lines) - 1:
                            sync_current_into_work()
                            cur_line_idx += 1
                            current_line = list(work_lines[cur_line_idx])
                            cursor_pos = min(cursor_pos, len(current_line))
                            prompt = f"{cur_line_idx + 1} | "
                            print()
                            _render_line(prompt, current_line, cursor_pos)

                    elif key == 'ENTER':
                        sync_current_into_work()
                        cur_line_idx += 1
                        if cur_line_idx >= len(work_lines):
                            work_lines.append("")
                        current_line = list(work_lines[cur_line_idx])
                        cursor_pos = len(current_line)
                        prompt = f"{cur_line_idx + 1} | "
                        print()
                        _render_line(prompt, current_line, cursor_pos)

                    elif key == 'BACKSPACE':
                        if cursor_pos > 0:
                            current_line.pop(cursor_pos - 1)
                            cursor_pos -= 1
                            _render_line(prompt, current_line, cursor_pos)

                    else:
                        if len(key) == 1 and key.isprintable():
                            current_line.insert(cursor_pos, key)
                            cursor_pos += 1
                            _render_line(prompt, current_line, cursor_pos)
                continue

            elif cmd == 'a' or (cmd.startswith('a') and cmd[1:].isdigit()):
                if cmd == 'a':
                    print("--- [APPEND MODE - End of File] Press ESC to return ---")
                    target_idx = len(lines)
                else:
                    target_idx = int(cmd[1:]) - 1
                    if target_idx < 0 or target_idx > len(lines):
                        print(f"Invalid line number. Current total lines: {len(lines)}")
                        continue
                    print(f"--- [APPEND MODE - Line {target_idx + 1}] Press ESC to return ---")

                mode = 'WRITE'
                current_line = []
                cursor_pos = 0
                line_num = target_idx + 1 if target_idx < len(lines) else len(lines) + 1
                prompt = f"{line_num} | "
                _render_line(prompt, current_line, cursor_pos)

                while mode == 'WRITE':
                    key = get_key()
                    if not key or key == 'IGNORE':
                        continue

                    if key == 'ESC':
                        print("\n--- [COMMAND MODE] ---")
                        if current_line:
                            save_state()
                            new_text = "".join(current_line)
                            if target_idx >= len(lines):
                                lines.append(new_text)
                            else:
                                lines.insert(target_idx, new_text)
                        mode = 'COMMAND'
                        break

                    elif key == 'LEFT':
                        if cursor_pos > 0:
                            cursor_pos -= 1
                            _render_line(prompt, current_line, cursor_pos)

                    elif key == 'RIGHT':
                        if cursor_pos < len(current_line):
                            cursor_pos += 1
                            _render_line(prompt, current_line, cursor_pos)

                    elif key in ('UP', 'DOWN'):
                        # Keep append mode focused on inserting new lines without leaking escape bytes
                        continue

                    elif key == 'ENTER':
                        save_state()
                        new_text = "".join(current_line)
                        if target_idx >= len(lines):
                            lines.append(new_text)
                        else:
                            lines.insert(target_idx, new_text)
                        target_idx += 1
                        current_line = []
                        cursor_pos = 0
                        line_num = target_idx + 1 if target_idx < len(lines) else len(lines) + 1
                        prompt = f"{line_num} | "
                        print()
                        _render_line(prompt, current_line, cursor_pos)

                    elif key == 'BACKSPACE':
                        if cursor_pos > 0:
                            current_line.pop(cursor_pos - 1)
                            cursor_pos -= 1
                            _render_line(prompt, current_line, cursor_pos)

                    else:
                        if len(key) == 1 and key.isprintable():
                            current_line.insert(cursor_pos, key)
                            cursor_pos += 1
                            _render_line(prompt, current_line, cursor_pos)
                continue

            elif cmd.startswith('dl'):
                arg = cmd[2:].strip()
                if not arg:
                    print("Invalid format. Use: dl<num> or dl <start>-<end> (e.g., dl1 or dl 2-5)")
                elif arg.isdigit():
                    target_idx = int(arg) - 1
                    if 0 <= target_idx < len(lines):
                        save_state()
                        deleted_line = lines.pop(target_idx)
                        print(f"Deleted line {target_idx + 1}: '{deleted_line}'")
                    else:
                        print(f"Line {target_idx + 1} not found.")
                else:
                    parsed, err = parse_range(arg, len(lines))
                    if err:
                        print(err)
                    else:
                        start, end = parsed
                        save_state()
                        for idx in range(end - 1, start - 2, -1):
                            lines.pop(idx)
                        print(f"Deleted lines {start}-{end}.")

            elif cmd == 'da':
                if lines:
                    save_state()
                    lines.clear()
                    print("All lines deleted.")
                else:
                    print("Document is already empty.")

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
                parts = cmd.split(maxsplit=1)
                if len(parts) > 1 and parts[1].strip():
                    filename = parts[1].strip()
                    try:
                        save_to_file(filename)
                        print(f"Saved to {filename}")
                    except Exception as e:
                        print(f"Failed to save: {e}")
                else:
                    print("Invalid format. Use: w <filename>")

            elif cmd.startswith('qw '):
                parts = cmd.split(maxsplit=1)
                if len(parts) > 1 and parts[1].strip():
                    filename = parts[1].strip()
                    try:
                        save_to_file(filename)
                        print(f"Saved to {filename}. Exiting...")
                        break
                    except Exception as e:
                        print(f"Failed to save: {e}")
                else:
                    print("Invalid format. Use: qw <filename>")

            elif cmd.startswith('ld '):
                parts = cmd.split(maxsplit=1)
                if len(parts) > 1 and parts[1].strip():
                    filename = parts[1].strip()
                    try:
                        with open(filename, 'r', encoding='utf-8') as f:
                            new_lines = [line.rstrip('\r\n') for line in f.readlines()]
                            save_state()
                            lines.clear()
                            lines.extend(new_lines)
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
                elif arg.isdigit():
                    target_idx = int(arg) - 1
                    if 0 <= target_idx < len(lines):
                        print(f"{target_idx + 1}: {lines[target_idx]}")
                    else:
                        print(f"Line {target_idx + 1} not found.")
                else:
                    parsed, err = parse_range(arg, len(lines))
                    if err:
                        print(err)
                    else:
                        start, end = parsed
                        for idx in range(start, end + 1):
                            print(f"{idx}: {lines[idx - 1]}")

            elif cmd == 'c':
                print("Invalid format. Use: c<line_number> (e.g., c1)")

            elif cmd.startswith('c') and cmd[1:].isdigit():
                target_idx = int(cmd[1:]) - 1

                if 0 <= target_idx < len(lines):
                    print(f"--- [CHANGE LINE {target_idx + 1}] Original: {lines[target_idx]} ---")
                    print("Arrows: move cursor | Type/Backspace: edit | ENTER or ESC: finish")
                    mode = 'WRITE'
                    prefix = ">>> "
                    current_line = list(lines[target_idx])
                    cursor_pos = len(current_line)
                    _render_line(prefix, current_line, cursor_pos)

                    while mode == 'WRITE':
                        key = get_key()
                        if not key or key == 'IGNORE':
                            continue

                        if key in ('ESC', 'ENTER'):
                            print("\n--- [COMMAND MODE] ---")
                            new_text = "".join(current_line)
                            if new_text != lines[target_idx]:
                                save_state()
                                lines[target_idx] = new_text
                                print(f"Line {target_idx + 1} updated.")
                            else:
                                print("No changes made.")
                            mode = 'COMMAND'
                            break

                        elif key == 'LEFT':
                            if cursor_pos > 0:
                                cursor_pos -= 1
                                _render_line(prefix, current_line, cursor_pos)

                        elif key == 'RIGHT':
                            if cursor_pos < len(current_line):
                                cursor_pos += 1
                                _render_line(prefix, current_line, cursor_pos)

                        elif key in ('UP', 'DOWN'):
                            continue

                        elif key == 'BACKSPACE':
                            if cursor_pos > 0:
                                current_line.pop(cursor_pos - 1)
                                cursor_pos -= 1
                                _render_line(prefix, current_line, cursor_pos)

                        else:
                            if len(key) == 1 and key.isprintable():
                                current_line.insert(cursor_pos, key)
                                cursor_pos += 1
                                _render_line(prefix, current_line, cursor_pos)

                else:
                    print(f"Line {target_idx + 1} not found.")
                continue

            elif cmd.startswith('cp'):
                arg = cmd[2:].strip()
                if not arg or not arg.isdigit():
                    print("Invalid format. Use: cp<num> or cp <num> (e.g., cp1 or cp 1)")
                else:
                    target_idx = int(arg) - 1
                    if 0 <= target_idx < len(lines):
                        save_state()
                        duplicated_line = lines[target_idx]
                        lines.insert(target_idx + 1, duplicated_line)
                        print(f"Duplicated line {target_idx + 1} to line {target_idx + 2}.")
                    else:
                        print(f"Line {target_idx + 1} not found.")

            elif cmd == "?" or cmd == "help":
                print("--- Chill Editor Help ---")
                print("  i               - Enter Write Mode (arrows move/edit, ESC to exit)")
                print("  a / a<num>      - Append text flexibly (e.g., a1)")
                print("  c<num>          - Change/edit an existing line (e.g., c1)")
                print("  ls / ls<num>    - List all lines or a specific line")
                print("  dl<num>         - Delete a specific line (e.g., dl1)")
                print("  da              - Delete all lines")
                print("  u               - Undo last change")
                print("  r               - Redo last undone change")
                print("  st/stl/stw/stc  - Show document statistics (all, lines, words, chars)")
                print("  w <file>        - Save the file")
                print("  qw <file>       - Save and exit")
                print("  ld <file>       - Load the file")
                print("  q               - Quit Chill")
                print("  qq              - Force quit without saving")
                print("  f <word>        - Search the word that you write")
                print("  rep <old>/<new> - Replace old word with new word")
                print("  cp<num>         - Duplicate a line below itself (e.g., cp1)")
                print("  clear           - Clear screen view without losing document")
                print("  ? or help       - Show this help menu")

            elif cmd.startswith("f "):
                keyword = cmd[2:].strip()
                found = False
                for idx, line in enumerate(lines):
                    if keyword in line:
                        print(f"[{idx + 1}] {line}")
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

            elif cmd == 'clear':
                if IS_WINDOWS:
                    os.system('cls')
                else:
                    sys.stdout.write("\033[2J\033[H\033[3J")
                    sys.stdout.flush()

            else:
                if cmd:
                    print(f"Unknown command: '{cmd}'")


if __name__ == "__main__":
    main()
