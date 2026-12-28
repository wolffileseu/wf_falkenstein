"""Give the dedicated server a console window of its own (hidden) and write its messages to a file.

etlded for Windows paints its input line into the console. With its output redirected to a file there is none,
GetConsoleScreenBufferInfo fails, CON_Show goes on with an uninitialised window size and now and then reads beyond
the stack: "Received signal 11". The messages themselves come over stderr, so only that one goes to the file.
Usage (started by bottest.py): consolerun.py <log file> <exe> [arguments ...]"""
import subprocess
import sys


def start(log, cmd, cwd):
    """Popen object of this helper; it lives as long as the server."""
    si = subprocess.STARTUPINFO(dwFlags=subprocess.STARTF_USESHOWWINDOW, wShowWindow=0)
    return subprocess.Popen([sys.executable, __file__, str(log), *map(str, cmd)], cwd=cwd, startupinfo=si, creationflags=subprocess.CREATE_NEW_CONSOLE)


if __name__ == "__main__":
    with open(sys.argv[1], "wb") as err, open("CONOUT$", "w") as out, open("CONIN$") as inp:
        sys.exit(subprocess.Popen(sys.argv[2:], stdin=inp, stdout=out, stderr=err).wait())
