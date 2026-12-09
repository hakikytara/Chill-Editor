import os
import sys
import platform

# Operating system detection
IS_WINDOWS = platform.system() == "Windows"

if IS_WINDOWS:
    import msvcrt
else:
    import select
    import termios
    import tty

def get_char():
    if IS_WINDOWS:
        if msvcrt.kbhit():
            ch = msvcrt.getch()
            try:
                return ch.decode('utf-8')
            except UnicodeDecodeError:
                return ''
        return ''
    else:
        fd = sys.stdin.fileno()
        old_settings = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            ch = sys.stdin.read(1)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        return ch

def consume_if_arrow_sequence():
    if IS_WINDOWS:
        return False
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        rlist, _, _ = select.select([fd], [], [], 0.02)
        if not rlist:
            return False
        seq = sys.stdin.read(1)
        if seq == '[':
            rlist2, _, _ = select.select([fd], [], [], 0.02)
            if rlist2:
                sys.stdin.read(1)
        return True
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)

def main():
    os.system('clear' if not IS_WINDOWS else 'cls')
    lines = []
    undo_stack = []
    redo_stack = []
    mode = 'COMMAND'

    def save_state():
        undo_stack.append(list(lines))
        redo_stack.clear()

    print("--- Chill Editor v0.18-1 ---")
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
            return None, f"Invalid range: start line cannot be greater than end line."

        return (start, end), None

    while True:
        if mode == 'COMMAND':
            try:
                cmd = input("chill> ").strip()
            except (KeyboardInterrupt, EOFError):
                print("\nUse 'q' or 'qw' to quit.")
                continue

            if cmd == 'q':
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
                print("--- [WRITE MODE] Press ESC to return to Command Mode ---")
                mode = 'WRITE'
                current_line = []

                line_num = len(lines) + 1
                print(f"{line_num} | ", end="", flush=True)

                while mode == 'WRITE':
                    char = get_char()
                    if not char:
                        continue

                    if ord(char) == 27:
                        if consume_if_arrow_sequence():
                            continue
                        print("\n--- [COMMAND MODE] ---")
                        if current_line:
                            save_state()
                            lines.append("".join(current_line))
                        mode = 'COMMAND'
                        break

                    elif char == '\n' or char == '\r':
                        print()
                        save_state()
                        lines.append("".join(current_line))
                        current_line = []

                        line_num = len(lines) + 1
                        print(f"{line_num} | ", end="", flush=True)

                    elif ord(char) == 127 or ord(char) == 8:
                        if current_line:
                            current_line.pop()
                            sys.stdout.write('\b \b')
                            sys.stdout.flush()

                    else:
                        current_line.append(char)
                        sys.stdout.write(char)
                        sys.stdout.flush()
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

                line_num = target_idx + 1 if target_idx < len(lines) else len(lines) + 1
                print(f"{line_num} | ", end="", flush=True)

                while mode == 'WRITE':
                    char = get_char()
                    if not char:
                        continue

                    if ord(char) == 27:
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

                    elif char == '\n' or char == '\r':
                        print()
                        save_state()
                        new_text = "".join(current_line)
                        if target_idx >= len(lines):
                            lines.append(new_text)
                        else:
                            lines.insert(target_idx, new_text)
                        target_idx += 1
                        current_line = []

                        line_num = target_idx + 1 if target_idx < len(lines) else len(lines) + 1
                        print(f"{line_num} | ", end="", flush=True)

                    elif ord(char) == 127 or ord(char) == 8:
                        if current_line:
                            current_line.pop()
                            sys.stdout.write('\b \b')
                            sys.stdout.flush()

                    else:
                        current_line.append(char)
                        sys.stdout.write(char)
                        sys.stdout.flush()
                continue

            elif cmd.startswith('dl'):
                arg = cmd[2:].strip()
                if not arg:
                    print("Invalid format. Use: dl<num> or dl <start>-<end> (e.g., dl1 or dl 2-5")
                elif arg.isdigit():
                    target_idx = int(arg) - 1
                    if 0 <= target_idx < len(lines):
                        save_state()
                        deleted_line = lines.pop(target_idx)
                        print(f"Deleted line {target_idx + 1}: '{deleted_line}'")
                    else:
                        print(f"Line {target_idx + 1} not found")
                else:
                    parsed, err = parse_range(arg, len(lines))
                    if err:
                        print(err)
                    else:
                        start, end = parsed
                        save_state()
                        for idx in range(end - 1, start -2, -1):
                            lines.pop(idx)
                        print(f"Deleted lines {start}-{end}.")

            elif cmd == 'da':
                if lines:
                    save_state()
                    lines.clear()
                    print("All lines deleted.")
                else:
                    print("Document is already empty.")

            elif cmd.startswith('w '):
                parts = cmd.split(maxsplit=1)
                if len(parts) > 1:
                    filename = parts[1]
                    try:
                        with open(filename, 'w') as f:
                            f.write("\n".join(lines) + "\n")
                        print(f"Saved to {filename}")
                    except Exception as e:
                        print(f"Failed to save: {e}")
                else:
                    print("Invalid format. Use: w <filename>")

            elif cmd.startswith('qw '):
                parts = cmd.split(maxsplit=1)
                if len(parts) > 1:
                    filename = parts[1]
                    try:
                        with open(filename, 'w') as f:
                            f.write("\n".join(lines) + "\n")
                        print(f"Saved to {filename}. Exiting...")
                        break
                    except Exception as e:
                        print(f"Failed to save: {e}")
                else:
                    print("Invalid format. Use: qw <filename>")

            elif cmd.startswith('ld '):
                parts = cmd.split(maxsplit=1)
                if len(parts) > 1:
                    filename = parts[1].strip()
                    try:
                        with open(filename, 'r', encoding='utf-8') as f:
                            new_lines = [line.rstrip('\r\n') for line in f.readlines()]
                            save_state()
                            lines.clear()
                            lines.extend(new_lines)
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
                    print("Type/Backspace to edit, press ENTER or ESC to finish:")
                    mode = 'WRITE'
                    prefix = ">>> "
                    current_line = list(lines[target_idx])
                    sys.stdout.write(f"{prefix}{''.join(current_line)}")
                    sys.stdout.flush()

                    while mode == 'WRITE':
                        char = get_char()
                        if not char:
                            continue

                        if ord(char) == 27 or char in ('\n', '\r'):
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

                        elif ord(char) == 127 or ord(char) == 8:
                            if current_line:
                                current_line.pop()
                                sys.stdout.write(f"\r\033[K{prefix}{''.join(current_line)}")
                                sys.stdout.flush()
                        
                        else:
                            current_line.append(char)
                            sys.stdout.write(f"\r\033[K{prefix}{''.join(current_line)}")
                            sys.stdout.flush()

                else:
                    print(f"Line {target_idx + 1} not found.")
                continue

            elif cmd == "?" or cmd == "help":
                print("--- Chill Editor Help ---")
                print("  i               - Enter Write Mode to insert text at the end")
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
                print("  f               - Search the word that you write")
                print("  rep <old>/<new> - Replace old word with new word")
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
                        print("Old text cnnot be empty.")
                    else:
                        replace_count = 0
                        updated_lines = []
                        for line in lines:
                            count = line.count(old_text)
                            if count > 0:
                                replace_count += count
                                updated_lines.append(line.replace(old_text, new_text))
                            else:
                                updated_lines.append()

                        if replaced_count > 0:
                            save_state()
                            lines = updated_lines
                            print(f"Replaced {replaced_count} occurrence(s) of '{old_text}' with '{new_text}'.")
                        else:
                            print(f"'{old_text}' not found.")

            else:
                if cmd:
                    print(f"Unknown command: '{cmd}'")

if __name__ == "__main__":
    main()
