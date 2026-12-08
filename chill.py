import os
import sys
import platform

# Deteksi sistem operasi
IS_WINDOWS = platform.system() == "Windows"

if IS_WINDOWS:
    import msvcrt
else:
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

def main():
    os.system('clear' if not IS_WINDOWS else 'cls')
    lines = []
    undo_stack = []
    redo_stack = []
    mode = 'COMMAND'

    def save_state():
        undo_stack.append(list(lines))
        redo_stack.clear()

    print("--- Chill Editor v0.17 ---")
    print("Ketik 'i' untuk menulis, 'st' untuk statistik, 'u' untuk undo, 'q' untuk keluar.")

    while True:
        if mode == 'COMMAND':
            try:
                cmd = input("chill> ").strip()
            except (KeyboardInterrupt, EOFError):
                print("\nGunakan perintah 'q' atau 'qw' untuk keluar.")
                continue

            if cmd == 'q':
                print("Keluar dari Chill...")
                break

            elif cmd == 'qq':
                print("Keluar paksa tanpa menyimpan.")
                break

            elif cmd == 'u':
                if undo_stack:
                    redo_stack.append(list(lines))
                    lines = undo_stack.pop()
                    print("Undo berhasil.")
                else:
                    print("Tidak ada riwayat untuk di-undo.")

            elif cmd == 'r':
                if redo_stack:
                    undo_stack.append(list(lines))
                    lines = redo_stack.pop()
                    print("Redo berhasil.")
                else:
                    print("Tidak ada riwayat untuk di-redo.")

            elif cmd == 'st' or cmd == 'stl' or cmd == 'stw' or cmd == 'stc':
                if not lines:
                    print("Dokumen kosong (0 baris, 0 kata, 0 karakter).")
                else:
                    total_lines = len(lines)
                    full_text = "\n".join(lines)
                    total_words = len(full_text.split())
                    total_chars = len(full_text)

                    if cmd == 'st':
                        print("--- Statistik Dokumen ---")
                        print(f"  Baris     : {total_lines}")
                        print(f"  Kata      : {total_words}")
                        print(f"  Karakter  : {total_chars}")
                    elif cmd == 'stl':
                        print(f"Total Baris : {total_lines}")
                    elif cmd == 'stw':
                        print(f"Total Kata  : {total_words}")
                    elif cmd == 'stc':
                        print(f"Total Karakter : {total_chars}")

            elif cmd == 'i':
                print("--- [WRITE MODE] Tekan ESC untuk kembali ke Command Mode ---")
                mode = 'WRITE'
                current_line = []

                line_num = len(lines) + 1
                print(f"{line_num} | ", end="", flush=True)

                while mode == 'WRITE':
                    char = get_char()
                    if not char:
                        continue

                    if ord(char) == 27:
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
                    print("--- [APPEND MODE - Akhir Baris] Ketik ESC untuk kembali ---")
                    target_idx = len(lines)
                else:
                    target_idx = int(cmd[1:]) - 1
                    if target_idx < 0 or target_idx > len(lines):
                        print(f"Nomor baris tidak valid. Total baris saat ini: {len(lines)}")
                        continue
                    print(f"--- [APPEND MODE - Baris {target_idx + 1}] Ketik ESC untuk kembali ---")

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

            elif cmd.startswith('dl') and cmd[2:].isdigit():
                target_idx = int(cmd[2:]) - 1
                if 0 <= target_idx < len(lines):
                    save_state()
                    deleted_line = lines.pop(target_idx)
                    print(f"Berhasil menghapus baris {target_idx + 1}: '{deleted_line}'")
                else:
                    print(f"Baris {target_idx + 1} tidak ditemukan.")

            elif cmd == 'da':
                if lines:
                    save_state()
                    lines.clear()
                    print("Semua baris berhasil dihapus.")
                else:
                    print("Dokumen sudah kosong.")

            elif cmd.startswith('w '):
                parts = cmd.split(maxsplit=1)
                if len(parts) > 1:
                    filename = parts[1]
                    try:
                        with open(filename, 'w') as f:
                            f.write("\n".join(lines) + "\n")
                        print(f"Berhasil disimpan ke {filename}")
                    except Exception as e:
                        print(f"Gagal menyimpan: {e}")
                else:
                    print("Format salah. Gunakan: w <nama_file>")

            elif cmd.startswith('qw '):
                parts = cmd.split(maxsplit=1)
                if len(parts) > 1:
                    filename = parts[1]
                    try:
                        with open(filename, 'w') as f:
                            f.write("\n".join(lines) + "\n")
                        print(f"Berhasil disimpan ke {filename}. Keluar...")
                        break
                    except Exception as e:
                        print(f"Gagal menyimpan: {e}")
                else:
                    print("Format salah. Gunakan: qw <nama_file>")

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
                            print(f"Berhasil memuat {filename} ({len(lines)} baris).")
                    except FileNotFoundError:
                        print(f"File '{filename}' tidak ditemukan.")
                    except Exception as e:
                        print(f"Gagal memuat file: {e}")
                else:
                    print("Format salah. Gunakan ld <nama_file>")

            elif cmd == 'ls' or (cmd.startswith('ls') and cmd[2:].isdigit()):
                if not lines:
                    print("(Kosong)")
                else:
                    if cmd == 'ls':
                        for idx, line in enumerate(lines, 1):
                            print(f"{idx}: {line}")
                    else:
                        target_idx = int(cmd[2:]) - 1
                        if 0 <= target_idx < len(lines):
                            print(f"{target_idx + 1}: {lines[target_idx]}")
                        else:
                            print(f"Baris {target_idx + 1} tidak ditemukan.")

            elif cmd == 'c':
                print("Format salah. Gunakan: c<nomor_baris> (contoh: c1)")

            elif cmd.startswith('c') and cmd[1:].isdigit():
                target_idx = int(cmd[1:]) - 1

                if 0 <= target_idx < len(lines):
                    print(f"--- [CHANGE BARIS {target_idx + 1}] Teks saat ini: {lines[target_idx]} ---")
                    print("Ketik tambahan teksnya, lalu tekan ESC:")

                    mode = 'WRITE'
                    current_line = []
                    print(f">>> {lines[target_idx]}", end="", flush=True)

                    while mode == 'WRITE':
                        char = get_char()
                        if not char:
                            continue

                        if ord(char) == 27:
                            print("\n--- [COMMAND MODE] ---")
                            if current_line:
                                save_state()
                                tambahan = "".join(current_line)
                                lines[target_idx] += tambahan
                            mode = 'COMMAND'
                            break

                        elif char == '\n' or char == '\r':
                            print()
                            if current_line:
                                save_state()
                                tambahan = "".join(current_line)
                                lines[target_idx] += tambahan
                            mode = 'COMMAND'
                            break

                        elif ord(char) == 127 or ord(char) == 8:
                            if current_line:
                                current_line.pop()
                                sys.stdout.write('\b \b')
                                sys.stdout.flush()

                        else:
                            current_line.append(char)
                            sys.stdout.write(char)
                            sys.stdout.flush()
                else:
                    print(f"Baris {target_idx + 1} tidak ditemukan.")
                continue

            elif cmd == "?" or cmd == "help":
                print("--- Chill Editor Help ---")
                print("  i             - Enter Write Mode to insert text at the end")
                print("  a / a<num>    - Append text flexibly (e.g., a1)")
                print("  c<num>        - Change/edit an existing line (e.g., c1)")
                print("  ls / ls<num>  - List all lines or a specific line")
                print("  dl<num>       - Delete a specific line (e.g., dl1)")
                print("  da            - Delete all lines")
                print("  u             - Undo last change")
                print("  r             - Redo last undone change")
                print("  st/stl/stw/stc- Show document statistics (all, lines, words, chars)")
                print("  w <file>      - Save the file")
                print("  qw <file>     - Save and exit")
                print("  q             - Quit Chill")
                print("  qq            - Force quit without saving")
                print("  f             - Search the word that you write")
                print("  ld <file>     - Load the file")
                print("  ? or help     - Show this help menu")

            elif cmd.startswith("f "):
                keyword = cmd[2:].strip()
                found = False
                for idx, line in enumerate(lines):
                    if keyword in line:
                        print(f"[{idx + 1}] {line}")
                        found = True
                if not found:
                    print(f"Kata '{keyword}' tidak ditemukan.")

            else:
                if cmd:
                    print(f"Perintah tidak dikenal: '{cmd}'")

if __name__ == "__main__":
    main()
