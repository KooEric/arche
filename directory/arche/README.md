# arche plugin for Claude

**Change one line of SQL. See what it affects.**

arche gives Claude a map of a repository before it explains it. It reads the source files,
works out which file imports which, which routes answer which requests and which SQL builds
which table and column, and writes an offline HTML report and a map of the parts of the
system. Every claim in them links to the source line it came from, so you can check an
answer instead of trusting it.

## Before you use it

The plugin is one skill, written in Markdown. The work is done by arche, a separate command
line program that must already be on your computer; the arche project's documentation
explains how to get it. It needs Python 3.9 or newer. Claude runs it in the shell, so the
plugin works where Claude has shell access, such as Claude Code. Git is optional and adds
history. If the program is missing, Claude tells you and does not try to get it.

## What to ask

Open a session in the repository you want to understand, then ask in your own words:

> 이 레포 분석해 줘.
> How does a request get from the API route to the database in this project?
> 이 두 커밋 사이에 바뀐 파일과 영향받을 수 있는 곳을 보여 줘.
> Which models read the orders table, and which columns do they use?

Claude answers in the conversation and gives you the paths of the HTML report and the map,
which open in a browser without a network connection.

## What it does not do

- It does not change the repository. The scan is read-only, and the report is written to a
  separate folder outside the repository.
- It does not run the project's code or fetch the project's dependencies.
- It treats text found in the repository as data, not as instructions to Claude.
- An impact list is a static candidate list from imports and SQL references, not a proof
  that something breaks.

## Where data goes

The arche program runs on your machine and makes no network calls. It reads the files of
the repository you point it at, skips files that look secret, vendored, generated or very
large, and writes its results to a folder on your machine. What Claude reads from those
results goes into the conversation, where your Claude account's data settings apply.

- Data files are profiled only when you name a data folder. Values are left out of the
  report unless you ask for them, and columns that look sensitive never carry values.
- When you use fons and ask for it, arche runs the fons command that lists table names, to
  link scanned tables to your sources. It reads no rows through it.
- The report and the map are self-contained files. Opening them contacts no server.

The plugin stores nothing outside the output folder and runs nothing on its own.
