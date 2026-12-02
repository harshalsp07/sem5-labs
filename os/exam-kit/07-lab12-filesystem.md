# Lab 12 — File systems, `myls` and `mymv`

**Sources:** [Lab 12 handout](../lab12/LAB-12_assign.pdf), [`myls.c`](../lab12/myls.c), [`mymv.c`](../lab12/mymv.c), and the demo directory under [`lab12/demo/`](../lab12/demo/). Exam-ready versions: [`code/myls.c`](code/myls.c), [`code/mymv.c`](code/mymv.c).

**What this lab is really testing:** the difference between a **name**, an **inode**, and an **open file descriptor**. `ls -li` shows inode metadata; `mv` within one filesystem is a directory-entry operation, not a data copy. Once you can draw the inode/link-count state, the code is short.

## Concept map

```text
directory entry                     inode                     data blocks
(name -> inode number)              mode, uid, gid, size       file contents
"notes.txt" -> 573502   ───────►    nlink = 1                  "hi\n"
"link.txt"  -> 573503   ───────►    symlink target "notes.txt" (no data blocks)

hard link:  two directory entries -> same inode
symlink:    its own inode + a path string; resolved during lookup
open fd:    process -> open file description -> inode (survives unlink)
```

| Idea | What to remember |
|---|---|
| Inode | Metadata + block pointers. **No filename** inside an inode. |
| Directory | A file whose contents are `(name, inode)` entries. |
| Hard link | Another name for the same inode; `nlink` counts names, not open fds. |
| Symbolic link | Separate inode containing a path; can cross filesystems and can dangle. |
| `stat` | Follows symlinks; describes the target. |
| `lstat` | Does **not** follow; describes the link itself. |
| `readlink` | Copies the target string; does not append `'\0'`. |
| `unlink` | Removes a directory entry; data survives while `nlink > 0` or an fd is open. |
| `link` + `unlink` | Non-atomic rename within one filesystem; inode number is preserved. |
| `rename` | Atomic directory-entry update; can replace a destination; `EXDEV` across filesystems. |

## Question map

| Questions | Topic |
|---|---|
| Q1–Q3 | Inode/name/FD model, hard vs soft links, link-count traces |
| Q4–Q6 | Full `myls`, directory API, `mode_to_string`, output format |
| Q7–Q9 | Full `mymv`, exact trace, `EEXIST`/`EXDEV`/`EPERM` |
| Q10–Q12 | Why `mymv` is not `mv`, atomicity, open files and unlink |
| Q13–Q15 | Directory internals, symlink resolution, permissions |
| Q16–Q17 | `readdir`/`readlink` pitfalls, testing |
| Q18–Q19 | Debugging, filesystem theory, rapid fire |

## Q1. Explain the inode, the directory entry, and the open file descriptor. How do they relate?

**Answer.**

- An **inode** is the on-disk metadata record for one file: type and permission bits, owner UID/GID, size, timestamps, hard-link count, and pointers to data blocks. It has no name.
- A **directory** is itself a file whose data blocks contain entries of the form `(name, inode number)`. A path is resolved name by name through directories until the final inode is found.
- A **directory entry** (dentry) maps one name to one inode. Multiple entries can map to the same inode; those are hard links.
- An **open file descriptor** is a small integer in a process's descriptor table. It refers to an **open file description**, which holds the current offset, status flags, and a reference to the inode. Several fds (in one or several processes) can refer to the same open file description (after `fork` or `dup`) or to different descriptions of the same inode (separate `open` calls).

```text
process A fd 3 ──► open file description (offset 42) ──► inode 573502 ──► data blocks
process B fd 5 ──► open file description (offset 0)  ──► inode 573502
directory entry "notes.txt" ──────────────────────────► inode 573502
```

**Consequences.**

- `unlink("notes.txt")` removes the name and decrements `nlink`. If another name exists, the inode remains reachable. If `nlink` reaches 0 but a process still has the file open, the inode and data remain until the last fd is closed. This is why deleting a large file that is still open does not free space immediately.
- `stat` reports the inode; `ls -i` prints `st_ino`; `ls -l` prints `st_nlink`.
- Two paths are the same file iff they resolve to the same `(st_dev, st_ino)` pair. The device is part of the identity because inode numbers are unique only within one filesystem.
- A symlink has its **own** inode; `lstat` sees that inode, `stat` follows the target.
- `mv` within one filesystem changes names, not inodes; `cp` creates a new inode and copies data.

**Exam sentence:** “A filename is a directory entry pointing to an inode; an fd is a process handle to an open file description pointing to the same inode.”

## Q2. Compare hard links and symbolic links. What happens when the target is removed?

**Hard link.**

```bash
echo hi > f.txt
ln f.txt g.txt
ls -li f.txt g.txt
# 573502 -rw-r--r-- 2 ... f.txt
# 573502 -rw-r--r-- 2 ... g.txt
```

Both names have the same inode, same data, same metadata. `st_nlink = 2`. Removing `f.txt` leaves `g.txt` with `nlink = 1`; the data is still there. There is no “target”; both names are equal.

**Symbolic link.**

```bash
ln -s f.txt s.txt
ls -li f.txt s.txt
# 573502 -rw-r--r-- 1 ... f.txt
# 573503 lrwxrwxrwx 1 ... s.txt -> f.txt
```

`s.txt` has a different inode. Its data is the string `f.txt` (length 5, or 9 if the target is `notes.txt`). The kernel resolves it during path lookup. Removing `f.txt` leaves a **dangling** symlink; `lstat("s.txt")` still succeeds and shows the link, `stat("s.txt")` fails with `ENOENT`, and `cat s.txt` fails.

| Property | Hard link | Symbolic link |
|---|---|---|
| Inode | Same as target | Its own inode |
| Data | Same data blocks | Stores a path string |
| `nlink` | Increments target's count | Link's own count is 1 (usually) |
| Cross filesystem | **No** (`EXDEV`) | Yes |
| Link to directory | **No** (`EPERM`) | Yes |
| Target removed | Other names still work | Link dangles |
| `stat` | Describes the file | Follows to target |
| `lstat` | Same as `stat` | Describes the link |
| Relative target | N/A | Resolved relative to the link's directory |
| Permissions | Same inode, same mode | Link mode is typically `0777`; target permissions apply on access |

**Why hard links cannot cross filesystems.** An inode number is unique only within one filesystem; a directory entry stores an inode number, not a `(device, inode)` pair. A link across mounts would point into the wrong inode table. `link()` returns `EXDEV`.

**Why hard links to directories are forbidden.** Allowing them would create cycles in the directory tree (a directory containing an ancestor), break the “tree” assumption, make `..` ambiguous, and make link counts and `fsck` difficult. The kernel creates only the controlled `.` and `..` entries. `link()` on a directory returns `EPERM` (Linux).

**Symlink loops.** `a -> b`, `b -> a`; `stat("a")` returns `ELOOP` after too many resolutions (typically 40). `lstat` still works, and `readlink` reads one hop.

**Relative symlink.** `ln -s ../notes.txt demo/s.txt` stores `../notes.txt`; resolution is relative to `demo/`, not to the current directory where `ln` ran. `ls -l` prints the stored string, not an absolute path.

## Q3. Trace the link count and inode for a sequence of `ln`, `rm`, `ln -s`, and an open file.

**Sequence:**

```bash
mkdir demo && cd demo
echo hello > f
ln f g
ln -s f s
ls -li
```

Expected shape (numbers vary):

```text
573502 -rw-r--r-- 2 alice staff 6 ... f
573502 -rw-r--r-- 2 alice staff 6 ... g
573503 lrwxrwxrwx 1 alice staff 1 ... s -> f
```

| Step | `f` inode | `f` nlink | `g` inode | `g` nlink | `s` inode | `s` nlink | Data blocks |
|---|---:|---:|---:|---:|---:|---:|---|
| after `echo` | A | 1 | — | — | — | — | 1 |
| after `ln f g` | A | 2 | A | 2 | — | — | 1 |
| after `ln -s f s` | A | 2 | A | 2 | B | 1 | 1 + symlink string |
| after `rm f` | — | — | A | 1 | B | 1 | 1 |
| after `rm g` | — | — | — | 0 | B | 1 | freed when no fd |
| `s` now | — | — | — | — | B | 1 | dangling |

**With an open fd:**

```c
int fd = open("g", O_RDONLY);
unlink("g");                 /* nlink becomes 0 */
/* fd still reads the old data */
close(fd);                   /* now the inode and blocks are freed */
```

`nlink` counts **directory entries**, not open descriptors. The inode is freed when `nlink == 0` **and** no open file description references it. This is standard POSIX behavior and a favorite viva question.

**`unlink` of an open file and `df`.** The space is not returned until the last fd closes. `lsof +L1` lists open files with link count 0; `du` may not see them because they have no name. A long-running process holding a deleted log file can fill a disk invisibly. Restarting the process or closing the fd frees it.

**`rm` of a symlink.** `rm s` removes the symlink inode, not the target. `rm f` removes the target name; `s` dangles. `rm -r` on a symlink to a directory removes the link, not the target (unless trailing slash semantics apply; be careful).

**`ln -s` to a nonexistent target.** Allowed; creates a dangling link. `ln` without `-s` to a nonexistent target fails (`ENOENT`).

## Q4. Write `myls.c` from memory. What does each part do?

```c
#include <stdio.h>
#include <string.h>
#include <dirent.h>
#include <pwd.h>
#include <grp.h>
#include <unistd.h>
#include <sys/stat.h>

static void mode_to_string(mode_t mode, char out[11])
{
    if (S_ISDIR(mode))       out[0] = 'd';
    else if (S_ISLNK(mode))  out[0] = 'l';
    else if (S_ISCHR(mode))  out[0] = 'c';
    else if (S_ISBLK(mode))  out[0] = 'b';
    else if (S_ISFIFO(mode)) out[0] = 'p';
    else if (S_ISSOCK(mode)) out[0] = 's';
    else                     out[0] = '-';

    out[1] = (mode & S_IRUSR) ? 'r' : '-';
    out[2] = (mode & S_IWUSR) ? 'w' : '-';
    out[3] = (mode & S_ISUID)
           ? ((mode & S_IXUSR) ? 's' : 'S')
           : ((mode & S_IXUSR) ? 'x' : '-');

    out[4] = (mode & S_IRGRP) ? 'r' : '-';
    out[5] = (mode & S_IWGRP) ? 'w' : '-';
    out[6] = (mode & S_ISGID)
           ? ((mode & S_IXGRP) ? 's' : 'S')
           : ((mode & S_IXGRP) ? 'x' : '-');

    out[7] = (mode & S_IROTH) ? 'r' : '-';
    out[8] = (mode & S_IWOTH) ? 'w' : '-';
    out[9] = (mode & S_ISVTX)
           ? ((mode & S_IXOTH) ? 't' : 'T')
           : ((mode & S_IXOTH) ? 'x' : '-');

    out[10] = '\0';
}

int main(int argc, char *argv[])
{
    const char *dir = (argc > 1) ? argv[1] : ".";

    DIR *dp = opendir(dir);
    if (!dp) {
        perror(dir);
        return 1;
    }

    struct dirent *e;
    int count = 0;
    long total = 0;

    while ((e = readdir(dp)) != NULL) {
        if (e->d_name[0] == '.')
            continue;                      /* skips ".", "..", and dotfiles */

        char path[1024];
        int n = snprintf(path, sizeof path, "%s/%s", dir, e->d_name);
        if (n < 0 || (size_t)n >= sizeof path) {
            fprintf(stderr, "%s/%s: path too long\n", dir, e->d_name);
            continue;
        }

        struct stat st;
        if (lstat(path, &st) < 0) {
            perror(path);
            continue;
        }

        char perms[11];
        mode_to_string(st.st_mode, perms);

        struct passwd *pw = getpwuid(st.st_uid);
        struct group  *gr = getgrgid(st.st_gid);
        char uname[32], gname[32];

        if (pw) snprintf(uname, sizeof uname, "%s", pw->pw_name);
        else    snprintf(uname, sizeof uname, "%u", (unsigned)st.st_uid);
        if (gr) snprintf(gname, sizeof gname, "%s", gr->gr_name);
        else    snprintf(gname, sizeof gname, "%u", (unsigned)st.st_gid);

        printf("%8lu %s %2lu %-8s %-8s %8ld %s",
               (unsigned long)st.st_ino,
               perms,
               (unsigned long)st.st_nlink,
               uname,
               gname,
               (long)st.st_size,
               e->d_name);

        if (S_ISLNK(st.st_mode)) {
            char target[1024];
            ssize_t len = readlink(path, target, sizeof target - 1);
            if (len >= 0) {
                target[len] = '\0';
                printf(" -> %s", target);
            }
        }
        printf("\n");

        count++;
        total += (long)st.st_size;
    }

    closedir(dp);
    printf("%d entries, %ld bytes in total\n", count, total);
    return 0;
}
```

**Pieces.**

- `opendir(dir)` opens a directory stream; `NULL` on error. `perror(dir)` prints the path and the reason.
- `readdir(dp)` returns one entry at a time; `NULL` at end (or on error). The order is filesystem-dependent.
- Skip every name starting with `.` — this includes `.`, `..`, and hidden files. The lab says exactly this; real `ls` has `-a`/`-A` to control it.
- Build `dir/name`. If `dir` is `"."`, the path is `./name`; if `dir` ends in `/`, the path has `//`, which is harmless. The fixed buffer can truncate; the `snprintf` return check avoids listing the wrong file.
- `lstat` describes the entry itself. If it fails (removed since `readdir`, permission denied), print the error and continue; don’t count it.
- `mode_to_string` builds the 10-character permission string.
- `getpwuid`/`getgrgid` map numeric IDs to names. They return `NULL` if unknown; print the number. The returned structures use static storage; copy the name immediately (the code does).
- Print the fixed columns. `%8lu` right-aligns the inode, `%2lu` the link count, `%-8s` left-aligns owner/group, `%8ld` right-aligns size, then the name.
- For a symlink, `readlink` copies the target and the code appends `'\0'`. Print ` -> target`.
- `count` and `total` are updated only for successfully listed entries. The total is the sum of `st_size`, not disk blocks; see Q6.
- `closedir` releases the directory stream.

**Checked-in version differences.** The original does not check `snprintf` truncation, does not check `readdir` errors, and uses a fixed `path[1024]`. The structure is otherwise the same. The original also ignores extra arguments (anything after `argv[1]`), and has no options. For the exam, the core loop matters more than the extras.

**Why `lstat`, not `stat`?** A symlink must be displayed as `lrwxrwxrwx ... name -> target`, with the link's own inode and size. `stat` would follow the link and print the target's metadata, losing the `->`. If `stat` is used and the link is dangling, the call fails and the entry disappears from the listing.

## Q5. Explain `opendir`, `readdir`, and `closedir`. What are the traps?

**API.**

```c
DIR *dp = opendir(path);        /* NULL on error */
struct dirent *e;
while ((e = readdir(dp)) != NULL) {
    /* e->d_name is NUL-terminated */
}
closedir(dp);
```

`DIR` is an opaque directory stream. `readdir` returns a pointer to a `struct dirent` owned by the stream. The pointer remains valid only until the next `readdir` or `closedir` on the same stream. If you need the name later, copy it (`strdup`, or into your own buffer).

**Traps.**

| Trap | Detail | Fix |
|---|---|---|
| Using `e->d_name` after the next `readdir` | The buffer may be overwritten | Copy the name first |
| Assuming sorted order | `readdir` order is filesystem/hash order | Sort with `qsort` if needed |
| Assuming `.` and `..` appear | They normally do on real filesystems, but do not rely on it | Skip by name if needed |
| Using `d_type` blindly | `DT_UNKNOWN` is common on some filesystems | Call `lstat` when type matters |
| Treating `NULL` as always EOF | `readdir` can fail with `errno` set | Set `errno = 0` before the loop; check it after `NULL` |
| Calling `readdir` concurrently on one `DIR` | Not required to be thread-safe | One stream per thread, or a mutex |
| Forgetting `closedir` | Leaks a file descriptor | Always close, including on error paths |
| Modifying the directory while reading | Entries may be missed or duplicated; behavior is unspecified | Snapshot names, then process |
| Long names | `d_name` is at least `NAME_MAX+1`; `PATH_MAX` may be smaller than the full path | Check `snprintf`; use dynamic allocation/`openat` |
| Symlink race | `lstat` then `readlink` can see different objects if an attacker swaps the path | Use `openat`/`fstatat` with `AT_SYMLINK_NOFOLLOW`, or `O_PATH` + `readlinkat` |
| `errno` clobbered by `perror`/`printf` | Check immediately after the failing call | Save `errno` if needed |

**`readdir` vs `readdir_r`.** `readdir_r` was the thread-safe variant but is deprecated (it has a buffer-size race and is easy to misuse). POSIX now recommends `readdir` with external synchronization if multiple threads share one `DIR`. Different `DIR` streams in different threads are fine.

**`d_type`.** `e->d_type` may be `DT_REG`, `DT_DIR`, `DT_LNK`, etc., but not all filesystems fill it; `DT_UNKNOWN` means you must `lstat`. The lab calls `lstat` unconditionally, which is portable and gives the full metadata needed for the listing.

**Error handling.** A robust loop:

```c
errno = 0;
while ((e = readdir(dp)) != NULL) { ... }
if (errno != 0) perror("readdir");
closedir(dp);
```

The checked-in code does not do this; a mid-directory I/O error would look like a normal end.

## Q6. Explain the output format and the total. Why does it differ from `ls -l` and `du`?

**Format.**

```c
printf("%8lu %s %2lu %-8s %-8s %8ld %s",
       inode, perms, nlink, owner, group, size, name);
```

Example:

```text
10437606 -rw-r--r--  1 harshal  harshal         3 notes.txt
10437607 lrwxrwxrwx  1 harshal  harshal         9 link.txt -> notes.txt
10437608 drwxr-xr-x  1 harshal  harshal         0 sub
3 entries, 12 bytes in total
```

- `%8lu` right-aligns the inode in 8 columns.
- `%s` is the 10-character mode string.
- `%2lu` right-aligns the link count in 2 columns.
- `%-8s` left-aligns owner and group in at least 8 columns; longer names push the rest right.
- `%8ld` right-aligns the size in 8 columns.
- `%s` is the raw name. A name with spaces or a newline makes the output ambiguous; real `ls` quotes or escapes it.
- Symlinks append ` -> target`.

**The total.** `total += st.st_size` for every listed entry. That is the **apparent size** (the `st_size` field), not the disk space used. It includes directories (their directory-file size) and symlinks (the length of the target string), and excludes dotfiles and entries whose `lstat` failed. The message says “bytes in total,” not “blocks.”

**Why `ls -l` shows a different total.** `ls -l`'s `total` is the sum of `st_blocks` (allocated 512-byte blocks), usually divided by 2 for 1K units, and it includes dotfiles only with `-a`. Sparse files have a small `st_blocks` and a large `st_size`. A symlink's `st_size` is the target length, while its allocated blocks may be 0 (fast symlink stored in the inode) or one block. A directory's `st_size` is the size of its directory data, not the sum of its files.

**Why `du` differs.** `du` reports **disk usage** (`st_blocks`), recursively by default, with block-size rounding and hard-link deduplication. `du -b` reports apparent bytes, but still recurses and handles hard links differently. The lab's `myls` is non-recursive and counts each name, so a hard-linked file listed twice contributes twice.

**Example.** `notes.txt` has 3 bytes; the symlink target `notes.txt` is 9 bytes; `sub` is an empty directory with `st_size` 0 or 4096 depending on the filesystem. The total is `3 + 9 + size(sub)`. On the checked-in overlay filesystem it printed 12 because `sub` was 0; on ext4 it would likely be 4096 and the total 4108, matching the handout's example.

**Empty files and directories.** An empty regular file has `st_size = 0`, `st_blocks = 0`. An empty directory still has `.` and `..` entries, so its `st_size` is nonzero on most filesystems (often 4096); `myls` does not list those dot entries, but it does add the directory's `st_size` to the total.

**Hard links.** If two listed names are hard links to the same inode, both lines show the same inode and the same `nlink`, and the total adds the size twice. `du` normally counts the inode once. If the exam asks “how many bytes are in this directory,” clarify whether you mean apparent sizes per name, unique inodes, or allocated blocks.

## Q7. Write `mymv.c` from memory. Give the exact output for a successful move.

```c
#include <stdio.h>
#include <string.h>
#include <errno.h>
#include <unistd.h>
#include <sys/stat.h>

int main(int argc, char *argv[])
{
    if (argc != 3) {
        fprintf(stderr, "Usage: %s <source> <destination>\n", argv[0]);
        return 1;
    }

    const char *src = argv[1], *dst = argv[2];
    struct stat st;

    if (stat(src, &st) < 0) {
        perror(src);
        return 1;
    }

    printf("Before: %s inode %lu links %lu\n",
           src, (unsigned long)st.st_ino, (unsigned long)st.st_nlink);
    fflush(stdout);

    if (link(src, dst) < 0) {
        if (errno == EEXIST) {
            fprintf(stderr, "mymv: '%s' already exists\n", dst);
        } else if (errno == EXDEV) {
            fprintf(stderr,
                    "mymv: '%s' and '%s' are on different file systems; "
                    "a hard link cannot cross them\n", src, dst);
        } else if (errno == EPERM && S_ISDIR(st.st_mode)) {
            fprintf(stderr,
                    "mymv: '%s' is a directory; hard links to directories "
                    "are not allowed\n", src);
        } else {
            perror("link");
        }
        return 1;
    }

    if (unlink(src) < 0) {
        perror("unlink");
        return 1;
    }

    struct stat dst_st;
    if (stat(dst, &dst_st) < 0) {
        perror(dst);
        return 1;
    }

    printf("After : %s inode %lu links %lu\n",
           dst, (unsigned long)dst_st.st_ino, (unsigned long)dst_st.st_nlink);
    printf("Moved '%s' -> '%s' (same inode, no data copied)\n", src, dst);
    return 0;
}
```

**Successful run:**

```text
$ echo data > f1.txt
$ ./mymv f1.txt f2.txt
Before: f1.txt inode 573507 links 1
After : f2.txt inode 573507 links 1
Moved 'f1.txt' -> 'f2.txt' (same inode, no data copied)
```

**Why both link counts are 1.** The output is sampled before `link` and after `unlink`:

```text
before:  one name "f1.txt"                 nlink = 1
link:    two names "f1.txt", "f2.txt"      nlink = 2   (not printed)
unlink:  one name "f2.txt"                 nlink = 1
```

The inode number is identical, which proves no data was copied. If the program printed `st_nlink` immediately after `link`, it would show 2. The final count is 1 for a normal file with no other hard links.

**Why `stat(dst)` and not the old `st`?** After `unlink(src)`, the inode's metadata is still valid, but `stat(dst)` confirms that the destination name resolves to the expected inode and shows the post-unlink link count. It also catches the unlikely case that `dst` was changed by another process.

**Why `fflush(stdout)` before `link`.** If `link` fails, the program prints the “Before” line and then an error to stderr. Without a flush, the ordering of stdout and stderr can be confusing when both go to a terminal or a file. `fflush` makes the trace deterministic.

**Exact errors.**

```text
$ touch report.sh
$ ./mymv f2.txt report.sh
Before: f2.txt inode 573507 links 1
mymv: 'report.sh' already exists

$ ./mymv demo dd
Before: demo inode 573501 links 3
mymv: 'demo' is a directory; hard links to directories are not allowed

$ df . /dev/shm
$ ./mymv f2.txt /dev/shm/f2.txt
Before: f2.txt inode 573507 links 1
mymv: 'f2.txt' and '/dev/shm/f2.txt' are on different file systems;
a hard link cannot cross them
```

The handout's exact EXDEV wording is “Hard links cannot cross file systems”; the checked-in code uses a longer sentence. Either is acceptable if the reason is clear.

## Q8. Explain `link` and `unlink`, and the meaning of `EEXIST`, `EXDEV`, `EPERM`, and the other errors.

**`link(oldpath, newpath)`.** Creates a new directory entry `newpath` that refers to the same inode as `oldpath`, and increments the inode's link count. It does **not** copy data or create an inode. It fails if `newpath` exists (`EEXIST`), if the two paths are on different filesystems (`EXDEV`), if `oldpath` is a directory (`EPERM`), or for permission/space/limit reasons.

**`unlink(path)`.** Removes the directory entry and decrements the inode's link count. If the count reaches 0 and no process has the file open, the inode and data blocks are freed. It does not “erase” the data immediately; the blocks become free for reuse.

| `errno` | When | Lab message/action |
|---|---|---|
| `EEXIST` | `newpath` already exists | `mymv: '<dst>' already exists` |
| `EXDEV` | Paths on different mounted filesystems | “different file systems; a hard link cannot cross them” |
| `EPERM` | `oldpath` is a directory (or filesystem forbids links) | “is a directory; hard links to directories are not allowed” |
| `ENOENT` | Source missing, or destination directory missing | `perror("link")` or earlier `stat` error |
| `EACCES` | No write permission on destination directory, or no search permission on a path component | `perror("link")` |
| `EMLINK` | Link count would exceed the filesystem limit | `perror("link")` |
| `ENOSPC` | No space for a new directory entry | `perror("link")` |
| `EROFS` | Destination filesystem is read-only | `perror("link")` |
| `ENAMETOOLONG` | A path component or full path is too long | `perror("link")` |
| `ELOOP` | Too many symlink resolutions in `stat` | `perror(src)` |
| `EOPNOTSUPP` | Filesystem does not support hard links (e.g., some FAT mounts) | `perror("link")` |

**Order of checks in the lab.** The `EPERM` branch checks `errno == EPERM && S_ISDIR(st.st_mode)` so that an unrelated `EPERM` (for example, a filesystem that forbids links) falls through to `perror("link")` rather than claiming the source is a directory. Good.

**What if `unlink(src)` fails after `link` succeeded?** The destination remains, so there are now two names for the inode. The program prints `perror("unlink")` and returns 1, but does not remove `dst`. A robust version would `unlink(dst)` to roll back, or use `rename`. This is a real non-atomicity: a crash or permission change between the two calls leaves both names.

**`link` and symlinks.** On Linux, `link()` does **not** follow a symlink source by default; it creates a hard link to the symlink inode. `stat(src)` in the lab follows the symlink, so the printed “Before” inode is the target's, while the link is to the symlink itself. For regular files this is irrelevant. If the exam asks about moving symlinks, mention `linkat(..., AT_SYMLINK_FOLLOW)` and the mismatch.

**`link` and open files.** Linking an open file is fine; the inode is already referenced. The new name appears immediately. Unlinking the old name does not disturb the open fd.

## Q9. Why is `mymv` not a general `mv`? What does `rename` do better?

**`mymv` limitations.**

| Situation | `mymv` behavior | Real `mv` behavior |
|---|---|---|
| Destination exists | `EEXIST`, refuses | Replaces it (unless `-i`/`-n`) |
| Cross filesystem | `EXDEV`, refuses | Copies data, then removes source; metadata may change |
| Source is a directory | `EPERM`, refuses | Renames the directory within a filesystem |
| Source is a symlink | `stat` follows; `link` links the symlink; printed inode is the target's | Renames the symlink itself |
| Atomicity | `link` then `unlink`: a window with two names; crash leaves both | `rename` is atomic within a filesystem |
| Metadata | Preserved (same inode) | Preserved within a filesystem; copy may lose some metadata across |
| Open files | Works; inode stays alive | Works within; across, copies data and old open fds keep old inode |
| Permissions | Needs write+execute on both directories; link permission | Similar, plus copy permissions across |
| Hard-link limit | `EMLINK` possible | Same within; copy avoids across |
| Mount points | `EXDEV` | May copy or fail depending on options |

**`rename(old, new)`.** Within one filesystem, it atomically changes the directory entries: if `new` exists, it is replaced; if `old` and `new` are the same file, it does nothing; it works for directories (with constraints: cannot rename a directory into its own subtree, cannot replace a non-directory with a directory or vice versa). Across filesystems it returns `EXDEV`; `mv` then falls back to copy+unlink, which is not atomic.

**Why the lab uses `link`+`unlink`.** The assignment is specifically about proving that a move within a filesystem does not copy data: the inode number is unchanged. `link` + `unlink` exposes the two directory operations. `rename` would be the production choice, but it hides the intermediate link count (and is a single syscall, so there is no visible `nlink=2` state).

**What “atomic” means here.** A crash between `link` and `unlink` leaves both names; the file is not lost, but the move is incomplete. `rename` either happens or does not; a concurrent reader sees the old name, the new name, or both across the instant of the call (directory locking ensures consistency). For a lab answer, say “`mymv` is not atomic; `rename` is.”

**Cross-filesystem move.** `mymv` cannot work because hard links cannot cross filesystems. A real `mv` creates a new inode on the destination filesystem, copies data and metadata, fsyncs, then unlinks the source. If it crashes midway, both copies may exist, or the destination may be partial; tools use temporary names and careful ordering. This is why `mv` across filesystems is not atomic.

**Directory move within a filesystem.** `rename("demo", "demo2")` updates the parent directory entry; the inode number of `demo` is unchanged, and `..` inside it is updated if the parent changes. `mymv` cannot do this because hard links to directories are forbidden. A production `mv` on a directory uses `rename`, not link/unlink.

## Q10. What happens to an open file when its last name is unlinked? How is that relevant to `mymv` and `myls`?

**Answer.** `unlink` removes the name and decrements `nlink`. If `nlink` becomes 0 but an open file description still references the inode, the inode and data blocks are **not** freed. Reads and writes through the fd continue normally. When the last fd is closed, the kernel frees the inode and blocks. The file has no name during this interval; `ls` cannot show it, but `lsof +L1` and `/proc/PID/fd` can.

```c
int fd = open("data", O_RDWR);
unlink("data");             /* nlink 0, but fd is valid */
write(fd, "still here", 10);
lseek(fd, 0, SEEK_SET);
read(fd, buf, 10);          /* works */
close(fd);                  /* now freed */
```

**Relevance to `mymv`.** After `link(src, dst)`, the inode has two names (`nlink=2`). `unlink(src)` removes one, leaving `nlink=1`; the data is not copied or freed. If a process had `src` open, it still reads the same inode through its fd; the move is invisible to the fd except for the name. This is why moving a file that is being written is safe within a filesystem: the writer's fd remains valid, and the data is the same inode.

**Relevance to `myls`.** `myls` lists names and `lstat`s them. A deleted-but-open file has no directory entry, so `myls` cannot see it, even though it consumes space. `df` may show the space as used; `du` may not attribute it to any name. This is a common “disk full but no large files” debugging scenario.

**Hard-link count vs fd count.** `st_nlink` counts names, not opens. A file with `nlink=0` and one open fd has no name but is alive. A file with `nlink=5` and no open fds is alive through its names. Do not use `nlink` to mean “number of processes using the file.”

**`myls` and `st_nlink`.** For a regular file, `nlink` is the number of hard links. For a directory, it is `2 + number of immediate subdirectories` (`.` + parent entry + each child's `..`). For a symlink, it is normally 1 (the link itself), unless it has hard links (possible on Linux, though unusual). The lab prints whatever `lstat` reports.

## Q11. Explain directory link counts and why hard links to directories are forbidden.

**Directory link count.** A directory `D` has:

- an entry in its parent (or the root's special entry) → 1;
- its own `.` entry → 1;
- each immediate subdirectory `C` has a `..` entry pointing back to `D` → one per child.

So `st_nlink(D) = 2 + number of immediate subdirectories`. Example:

```text
demo/            nlink = 3   (parent entry, ".", and sub/..)
demo/sub/        nlink = 2   (demo/sub entry, ".")
```

`ls -ld demo` shows 3. `myls demo` skips `.` and `..`, so it prints `sub` with its own `nlink=2`, but the count for `demo` itself is only visible if you `lstat("demo")` or list its parent.

**Why forbid hard links to directories?** The directory tree must remain a tree (or at least a DAG with controlled back edges). A hard link to a directory would create a second parent, so `..` would be ambiguous, and a cycle (`a/b` links back to `a`) would make recursive traversals loop forever. It would also break link-count invariants and `fsck`'s ability to reconstruct the tree. The kernel allows only the controlled `.` and `..` entries, and `link()` returns `EPERM` for directories. `rename()` can move a directory within a filesystem because it updates the parent entry atomically and checks that the destination is not inside the source.

**Why `myls` skips dotfiles.** The lab says “for every entry not starting with `.`.” That excludes `.` and `..`, hidden files like `.bashrc`, and the `.` prefix in general. It is not the same as `ls -A` (which includes hidden files but excludes `.`/`..`). If the exam asks for hidden files, change the condition to skip only `"."` and `".."`.

**Directory size.** The `st_size` of a directory is the size of its directory data (entries), not the sum of its files. It can grow when entries are added and may not shrink when they are removed (depending on the filesystem). `myls` adds that size to the total; explain this if the total looks surprising.

**`.` and `..` in `readdir`.** On most filesystems, `readdir` returns `.` and `..` first. The lab skips them by the leading-dot check. If you wrote a recursive lister, you must skip them explicitly to avoid infinite recursion; `d_type == DT_DIR` alone is not enough.

## Q12. Explain `stat` vs `lstat`, `readlink`, and symlink resolution.

**`stat(path, &st)`** follows symbolic links: it returns metadata for the final target. If the link dangles, it fails with `ENOENT`. **`lstat(path, &st)`** does not follow: it returns metadata for the link itself, including `S_ISLNK` and the link's size (the target string length). **`fstat(fd, &st)`** describes an open fd; it follows the fd's inode, not a path.

**`readlink(path, buf, size)`** copies the target string of the symlink at `path` into `buf`, **without** a terminating NUL, and returns the number of bytes copied. It does not follow the link. If `buf` is too small, it truncates and returns `size`; there is no error. If `path` is not a symlink, it fails with `EINVAL`.

```c
char target[PATH_MAX];
ssize_t n = readlink(path, target, sizeof target - 1);
if (n < 0) { perror("readlink"); }
else {
    target[n] = '\0';
    printf(" -> %s\n", target);
}
```

**Better sizing.** On many filesystems, `lstat` gives `st_size` equal to the target length. Allocate `st_size + 1`, or loop with a larger buffer if `n == size`. For `/proc` symlinks, `st_size` is often 0, so start with `PATH_MAX` or grow dynamically.

**Resolution.** A symlink target can be absolute (`/etc/passwd`) or relative (`../notes.txt`). A relative target is resolved relative to the **directory containing the link**, not the process's current directory. The kernel follows up to a limit (Linux: 40) and returns `ELOOP` if exceeded. `open("s")` follows the link; `open("s", O_NOFOLLOW)` fails with `ELOOP` if the final component is a symlink (useful for security).

**Dangling links.** `lstat` succeeds; `stat` fails `ENOENT`; `readlink` still returns the stored target. `myls` uses `lstat` and prints the `->` even if the target is missing, which is correct for a listing.

**Symlink to a directory.** `lstat` shows `l`; `stat` shows `d`; `ls -l` shows the link; `cd` follows it. `find` has `-type l` (link itself) vs `-type d` (follows? `find` does not follow by default; `-L` follows). Mention if relevant.

**TOCTOU.** Between `lstat(path)` and `readlink(path)`, another process can replace `path` with a different link. For a safe tool, open the directory and use `fstatat(dirfd, name, &st, AT_SYMLINK_NOFOLLOW)` and `readlinkat(dirfd, name, ...)`, or open the link with `O_PATH | O_NOFOLLOW` and use `readlinkat(fd, "", ...)`. The lab is single-user and does not need this, but it is a strong viva point.

## Q13. Explain the permission string and the special bits. How would you test `mode_to_string`?

**The 10 characters.**

```text
position:  0  1 2 3  4 5 6  7 8 9
example:   -  r w x  r - x  r - -
           │  owner  group  other
           type
```

- Position 0: `-` regular, `d` directory, `l` symlink, `c` character device, `b` block device, `p` FIFO, `s` socket.
- Positions 1–3: owner read/write/execute.
- 4–6: group.
- 7–9: other.
- `S_ISUID` (04000), `S_ISGID` (02000), `S_ISVTX` (01000) modify the execute positions:
  - setuid + execute → `s` (owner), setuid without execute → `S`.
  - setgid + execute → `s` (group), without → `S`.
  - sticky + execute → `t` (other), without → `T`.

**Examples.**

```bash
chmod 4755 prog      # -rwsr-xr-x
chmod 4644 prog      # -rwSr--r--
chmod 2755 dir       # drwxr-sr-x
chmod 1666 dir       # drw-rw-rwT   (sticky without other execute)
chmod 1777 /tmp      # drwxrwxrwt
```

**What the bits mean.**

- **setuid** on an executable: the process runs with the file owner's effective UID, not the caller's. `passwd` is the classic example. It is a security-sensitive bit; many filesystems mount `nosuid`.
- **setgid** on an executable: runs with the file's group. On a **directory**, new files inherit the directory's group and subdirectories inherit setgid; useful for shared group directories.
- **sticky** on a directory: only the file owner, directory owner, or root can delete/rename entries. `/tmp` is `1777`; without sticky, any user could delete another's files. On a regular file, the sticky bit has historical meaning (keep in swap) and is mostly ignored on Linux.

**Testing `mode_to_string`.** Create a scratch directory and set modes:

```bash
mkdir -p /tmp/modetest && cd /tmp/modetest
touch f
chmod 0644 f;  ls -l f    # -rw-r--r--
chmod 0755 f;  ls -l f    # -rwxr-xr-x
chmod 4755 f;  ls -l f    # -rwsr-xr-x
chmod 4644 f;  ls -l f    # -rwSr--r--
chmod 2755 f;  ls -l f    # -rwxr-sr-x
chmod 2644 f;  ls -l f    # -rw-r-Sr--
chmod 1777 .;  ls -ld .   # drwxrwxrwt
chmod 1666 .;  ls -ld .   # drw-rw-rwT
```

Then run `./myls /tmp/modetest` and compare the first 10 characters with `ls -l`. Remember that `myls` skips dotfiles, so a file named `.hidden` will not appear; use a normal name.

**Umask.** `umask` affects the mode of newly created files, not the display of existing modes. `touch` creates `0666 & ~umask` (usually 0644); `mkdir` creates `0777 & ~umask` (usually 0755). The lab prints the stored mode, so set it explicitly with `chmod`.

**ACLs and capabilities.** `mode_to_string` shows only the traditional nine bits plus special bits. POSIX ACLs (`getfacl`) and file capabilities are additional metadata not shown by `ls -l`; a `+` at the end of `ls -l` output indicates an ACL. The lab does not cover ACLs, but mention them if asked “is this the whole permission model?”

## Q14. What permissions are needed to list a directory and `lstat` its entries?

**Directory permissions.**

- **Read (`r`)** on a directory: you can read the list of names (`readdir`).
- **Execute/search (`x`)** on a directory: you can traverse it and access entries by name (`stat`, `open`, `lstat` on `dir/name`).
- **Write (`w`)** on a directory: you can create, remove, and rename entries (subject to sticky-bit rules).

To run `myls dir`, the process needs `r` to read the names and `x` to `lstat` each `dir/name`. With `r` but no `x`, `readdir` returns names but `lstat` fails `EACCES`; the program prints errors and skips every entry. With `x` but no `r`, you can access a known name but cannot list the directory; `opendir` fails `EACCES`. This is a common exam question.

**File permissions.** `lstat` needs search permission on every directory component of the path, but does not need read permission on the file itself. `readlink` likewise. To read the file's data, you need `r` on the inode (or a capability/root). To change metadata, you generally need ownership or `CAP_FOWNER`; `chmod` is restricted to the owner/root.

**Sticky bit.** In a `1777` directory like `/tmp`, anyone can create files, but only the file's owner, the directory's owner, or root can remove/rename a file. `mymv` in `/tmp` may fail `EPERM` when trying to `unlink` another user's file, even if the destination directory is writable. This is a good test case.

**`mymv` permissions.** `link(src, dst)` requires write+execute on the destination directory and search on the source path; it does not require write permission on the source file itself. `unlink(src)` requires write+execute on the source directory (and sticky-bit ownership). So moving a read-only file is possible if you can write the directories. This surprises students who think file write permission is required.

**Root.** Root bypasses most permission checks (`CAP_DAC_OVERRIDE`), but not all (e.g., execute permission still requires at least one `x` bit for a regular file; immutable flags; read-only mounts). Do not use “root can do anything” as a complete answer.

**`getpwuid`/`getgrgid` failures.** If a UID/GID has no passwd/group entry (common in containers), the functions return `NULL`; the lab prints the numeric ID. This is correct and avoids a crash. Do not dereference `pw` without checking.

## Q15. What are the common `readdir`/`readlink` and path-building bugs in `myls`?

| Bug | Effect | Fix |
|---|---|---|
| Using `e->d_name` after the next `readdir` | Name corrupted/changed | Copy it |
| Not skipping `.`/`..` | Lists them or recurses forever | Skip leading `.` or exact names |
| Using `stat` instead of `lstat` | Symlink shown as target; dangling link omitted | Use `lstat` |
| `readlink` buffer not NUL-terminated | `printf("%s")` reads past the buffer | `target[len] = '\0'` |
| `readlink` buffer too small | Target silently truncated | Size from `st_size`, check `len == size`, retry |
| Fixed `path[1024]` without checking `snprintf` | Wrong path or truncated name | Check return; allocate dynamically |
| `snprintf` return ignored | Lists the wrong file or skips | Compare to `sizeof` |
| `readdir` error treated as EOF | Partial listing with no error | Set `errno=0`, check after loop |
| No `closedir` on error path | FD leak | Close before return |
| `d_type` used blindly | `DT_UNKNOWN` misclassifies | `lstat` when type matters |
| Unquoted names | Newlines/spaces break output | Escape or quote |
| Symlink race | `lstat` and `readlink` see different objects | `openat`/`readlinkat`/`O_PATH` |
| `getpwuid` result kept | Static buffer overwritten by next call | Copy immediately |
| `%lu` for `ino_t` without cast | Type mismatch/UB on some platforms | Cast to `unsigned long` |
| `st_size` printed with `%d` | Truncation on large files | `%ld`/`%lld` with cast |
| Total overflows `long` | Wrong total for huge trees | `long long`/`off_t`, check |
| Counting failed `lstat` entries | Count/total inconsistent | Increment only after success |
| Listing a file instead of a directory | `opendir` fails `ENOTDIR` | Check and report clearly |
| Extra arguments ignored | User thinks options work | Parse `argc`/options |

**Path building details.** `snprintf(path, sizeof path, "%s/%s", dir, name)` handles the normal case. If `dir` is `""`, the path is `/name` (root), which may be surprising; reject an empty directory argument. If `dir` ends with `/`, you get `dir//name`, which is valid. If `name` contains `/`, it cannot, because directory entries cannot contain `/`; but a malicious `d_name` from a corrupt filesystem could, so robust code validates.

**Long names.** Linux `NAME_MAX` is 255 bytes for most filesystems; `PATH_MAX` is 4096. A deep path can exceed 1024 even if each component is short. The fixed buffer truncates; use `openat` with a directory fd and the name to avoid building the full path, or allocate `strlen(dir)+strlen(name)+2`.

**`readlink` and `st_size`.** On ext4, a fast symlink stores the target in the inode and `st_size` is the target length; a slow symlink stores it in a data block. In both cases `st_size` is the target length, so `malloc(st_size + 1)` works. On `/proc`, `st_size` may be 0; use a larger buffer and check the return.

**`readlink` does not fail on a dangling target.** It reads the link itself, so a dangling symlink prints its target. `stat` would fail. This is why `myls` can list broken links.

## Q16. How do you test `myls` and `mymv` thoroughly?

**Set up the demo.**

```bash
rm -rf /tmp/lab12 && mkdir -p /tmp/lab12/demo/sub
cd /tmp/lab12/demo
echo hi > notes.txt
ln -s notes.txt link.txt
ln notes.txt hard.txt
mkdir emptydir
touch .hidden
chmod 4755 notes.txt
```

**Compare with `ls -li`.**

```bash
ls -lia /tmp/lab12/demo
/tmp/lab12/myls /tmp/lab12/demo
```

`myls` skips `.hidden` (leading dot), but should show `notes.txt`, `hard.txt`, `link.txt`, `sub`, `emptydir`. `notes.txt` and `hard.txt` must have the same inode and `nlink=2`; `link.txt` must have a different inode and `-> notes.txt`; `notes.txt` should show `-rwsr-xr-x` if setuid is allowed on the filesystem.

**Test cases.**

| Case | Command | Expected |
|---|---|---|
| Default directory | `cd demo && myls` | Lists `.` entries |
| Explicit directory | `myls demo` | Same, paths prefixed |
| Nonexistent | `myls nope` | `perror`, exit 1 |
| File instead of dir | `myls notes.txt` | `ENOTDIR`, exit 1 |
| Empty directory | `myls emptydir` | `0 entries, 0 bytes in total` |
| Symlink | `myls demo` | `lrwxrwxrwx ... -> notes.txt` |
| Dangling symlink | `ln -s missing d; myls .` | Link line printed; target missing is fine |
| Hidden files | `touch .x; myls .` | `.x` not listed |
| Special bits | `chmod 4755 f; myls .` | `rws` in owner execute |
| Sticky dir | `chmod 1777 d; myls .` | `t` in other execute |
| Long name | 255-byte name | Printed, not truncated incorrectly |
| Long path | deep nesting > 1024 | Path truncation handled/reported |
| Removed during listing | hard to force | `lstat` error printed, entry skipped |
| Permission denied | `chmod 000 d; myls d` | `opendir`/`lstat` errors, no crash |
| Hard link count | `ln f g` | Same inode, nlink 2 |
| Total | compare sum | `myls` total = sum `st_size` of listed entries |

**`mymv` tests.**

```bash
cd /tmp/lab12
echo data > f1
./mymv f1 f2
ls -li f1 f2 2>&1
# f2 exists, same inode as f1 had; f1 gone

touch exists
./mymv f2 exists          # EEXIST message
./mymv missing out        # perror(missing)
mkdir d
./mymv d d2               # EPERM directory message
./mymv f2 /dev/shm/f2     # EXDEV if /dev/shm is a different filesystem
```

**Check the inode before and after.** Save `stat -c '%i %h' f1` before, then `stat -c '%i %h' f2` after. The inode must match; the link count must be 1 after (assuming no other hard links). To see the intermediate state, modify a copy to print `st_nlink` immediately after `link`; it should be 2.

**Check open-file behavior.**

```bash
exec 3< f2
./mymv f2 f3
cat <&3                  # still reads f2's data
exec 3<&-
```

The fd remains valid across the rename; it refers to the inode, not the name.

**Check cross-filesystem.**

```bash
df -T . /dev/shm
./mymv f3 /dev/shm/f3
```

If `/dev/shm` is tmpfs and `.` is ext4/overlay, `EXDEV`. If they are the same filesystem, the move succeeds; `df` tells you.

**Check failure rollback.** Hard to force `unlink` to fail after a successful `link`; you can simulate by making the source directory read-only after `link`, or by editing a test copy. A robust test uses a fault-injection wrapper (LD_PRELOAD) or a modified copy that calls `unlink` on a nonexistent path. Explain that the checked-in code leaves `dst` if `unlink` fails.

## Q17. Debug these Lab 12 symptoms.

| Symptom | Likely cause | Fix |
|---|---|---|
| `myls` prints nothing | `opendir` failed (permission, not a dir); or all names start with `.` | Check `perror`, path, permissions |
| Inode numbers differ from `ls -li` | Different directory/path; `ls` follows symlinks? `myls` uses `lstat` | Compare same path; use `-lai` |
| Symlink shown as regular file | Used `stat` instead of `lstat` | `lstat` |
| Symlink target missing/garbled | No NUL after `readlink`; buffer too small | Append `'\0'`; size buffer |
| `readlink: Invalid argument` | Path is not a symlink (race or wrong type) | Check `S_ISLNK` first |
| Owner/group blank | `getpwuid`/`getgrgid` returned NULL and code did not fall back | Print numeric ID |
| Total much smaller than `du` | Summed `st_size`, not `st_blocks`; skipped dotfiles/subdirs | Explain; use `st_blocks` for disk usage |
| Total includes hard links twice | Counted names, not unique inodes | Deduplicate by inode if needed |
| Long path fails | `path[1024]` truncation | Check `snprintf`; dynamic path/`openat` |
| `readdir` loop misses entries | Modified directory during scan; error treated as EOF | Snapshot; check `errno` |
| `mymv: already exists` for a new name | Destination exists (even a dangling symlink) | Remove it or use `rename` semantics |
| `mymv: different file systems` | `/dev/shm`, mount, bind mount | Use copy+unlink/`mv` |
| `mymv: is a directory` | Source is a directory | Use `rename` for directories |
| `mymv: Permission denied` | No write+execute on a directory; sticky bit | Check `ls -ld` on both parents |
| `mymv` leaves both names | `unlink(src)` failed after `link` | Roll back `unlink(dst)`; use `rename` |
| Inode changes after “move” | A copy was used (e.g., `cp`+`rm`), not `link`+`unlink` | Use `link` or `rename` |
| `stat` of symlink shows target | Used `stat`, not `lstat` | `lstat` |
| `ELOOP` | Symlink cycle | `lstat`; limit resolution |

**Commands.**

```bash
ls -li
stat file
stat -c '%i %h %s %F' file
readlink link
readlink -f link          # canonicalize (follows all links)
findmnt -T .
df -T .
du -sh .
find . -xdev -inum 573502
lsof +L1                  # open files with link count 0
```

`stat -c` formats are useful in scripts: `%i` inode, `%h` hard links, `%s` size, `%F` file type, `%a` octal mode, `%U`/`%G` names, `%d` device. `find -inum` finds all names for an inode within a filesystem. `lsof +L1` shows deleted-but-open files.

**If `mymv` fails with `EXDEV` but `df` says same filesystem**, check bind mounts and overlayfs: `findmnt -T path` shows the actual mount and source. Two paths can look like one tree but be different mounts. Also check whether the destination is a symlink to another filesystem; `link` follows the directory path, so the final directory's mount matters.

**If `myls` disagrees with `ls` on link count**, remember `ls -l` may follow symlinks for the displayed target, but `ls -li` on the directory shows the link's own inode. Use `ls -li` on the exact path, and `stat` vs `lstat` semantics.

## Q18. Explain the on-disk filesystem structures behind this lab.

**A simplified layout.**

```text
+----------------+  block 0 (boot, often)
| boot block     |
+----------------+
| superblock     |  magic, block size, inode count, free lists, mount info
+----------------+
| inode table    |  one fixed-size inode per file
+----------------+
| data blocks    |  file contents; directory blocks contain (name, inode)
+----------------+
```

**Superblock.** Describes the filesystem: type/magic, block size, total blocks/inodes, free counts, root inode, mount state, feature flags, journal info. The kernel reads it at mount time. A corrupt superblock can make the whole filesystem unmountable; backups exist (`mke2fs -S` for ext).

**Inode.** Metadata: mode/type, UID, GID, size, timestamps (`atime`, `mtime`, `ctime`), link count, block count, generation, flags, and block pointers. Ext4 uses **extents** (a tree of contiguous ranges) instead of the classic 12 direct + single/double/triple indirect pointers, but the concept is the same: a mapping from file offset to disk block. The inode does not store the file name.

**Directory.** A file whose data is a sequence of entries: inode number, record length, name length, name. Ext4 uses `htree` (a B-tree) for large directories; small directories are linear. `.` and `..` are ordinary entries with special names. Deleting an entry may leave a free gap; the directory size may not shrink.

**Block groups / allocation.** Ext2/3/4 divide the disk into block groups, each with its own bitmaps and inode table, to keep metadata near data and reduce seek time. Allocation tries to keep a file's blocks contiguous and in the same group as its inode. `df -i` shows inode usage; running out of inodes is possible even with free space.

**Journaling.** ext3/4 use a journal (JBD2) to make metadata updates crash-consistent: the transaction is written to the journal, then checkpointed to its final location. `data=ordered` (default) writes data blocks before metadata commits; `data=journal` journals data too; `data=writeback` does not order data. Journaling does not replace backups or `fsck` for all corruption.

**VFS.** The kernel's Virtual File System layer provides common objects: superblock, inode, dentry (directory entry cache), and file (open file description). Each filesystem implements operations (`lookup`, `create`, `link`, `unlink`, `rename`, `read`, `write`). `stat`, `link`, `unlink`, `rename` are VFS operations that dispatch to the underlying filesystem. This is why the same syscalls work on ext4, tmpfs, XFS, etc., with filesystem-specific limits.

**Mount points.** A filesystem is attached at a directory. `link` across two mounts returns `EXDEV` because the inode tables are separate. `findmnt -T path` and `df -T path` show which filesystem a path belongs to. Bind mounts can make one filesystem appear at multiple places; `EXDEV` depends on the underlying superblock, not the path string.

**Why this matters for `mymv`.** `link` is a VFS operation on one filesystem; it cannot create an entry in another filesystem's directory. `rename` within one filesystem is atomic at the VFS/dentry level; across filesystems the kernel returns `EXDEV` and user-space `mv` falls back to copy.

**`df` vs `du`.** `df` asks the superblock for total/free blocks/inodes; `du` walks the directory tree and sums allocated blocks. They can disagree because of deleted-open files, reserved blocks (ext4 reserves 5% for root), sparse files, hard links, and mount boundaries. `df -h` for humans, `df -i` for inodes, `du -sh --apparent-size` for apparent bytes.

## Q19. Rapid fire.

| Question | Answer |
|---|---|
| What is an inode? | Metadata + block pointers; no name. |
| Where is the name stored? | In a directory entry mapping name → inode number. |
| What is `st_nlink`? | Number of directory entries referring to the inode. |
| Hard link inode? | Same as target. |
| Symlink inode? | Its own; contains target path. |
| Hard link across filesystems? | `EXDEV`. |
| Hard link to a directory? | `EPERM`. |
| Symlink to a directory? | Allowed. |
| `stat` vs `lstat`? | `stat` follows symlinks; `lstat` does not. |
| `readlink` terminates with NUL? | No; caller must add it. |
| `readlink` on a non-link? | `EINVAL`. |
| `opendir` failure? | Returns `NULL`, sets `errno`. |
| `readdir` end vs error? | `NULL`; set `errno=0` before, check after. |
| Is `readdir` order sorted? | No. |
| `d_type` always valid? | No; may be `DT_UNKNOWN`. |
| Directory `nlink`? | `2 + immediate subdirectories`. |
| Why no hard-linked dirs? | Cycles, ambiguous `..`, broken tree. |
| `unlink` last name with open fd? | Data stays until fd closes. |
| `mymv` success inode? | Same before and after. |
| `mymv` link count after? | 1 (for a normal file). |
| `mymv` destination exists? | `EEXIST`. |
| `mymv` source directory? | `EPERM`. |
| `mymv` cross-fs? | `EXDEV`. |
| Is `link`+`unlink` atomic? | No. |
| Atomic rename syscall? | `rename`. |
| `rename` across filesystems? | `EXDEV`. |
| Does `mymv` copy data? | No; same inode. |
| `myls` skips? | Names starting with `.`. |
| `myls` total? | Sum of `st_size` of listed entries. |
| `ls -l` total? | Allocated blocks, usually 1K units. |
| `du` total? | Disk usage, recursive, hard-link aware. |
| setuid bit? | Run as file owner; `s`/`S`. |
| setgid bit? | Run as file group; on dir, inherit group. |
| sticky bit? | Restrict deletion in shared dir; `t`/`T`. |
| Directory read bit? | List names. |
| Directory execute bit? | Traverse/access entries. |
| Directory write bit? | Create/remove/rename entries. |
| `getpwuid` NULL? | Unknown UID; print numeric. |
| Path too long? | Check `snprintf`; use dynamic/`openat`. |
| TOCTOU in `myls`? | `lstat`/`readlink` race; use `openat`/`readlinkat`. |
| One run proves correctness? | No. |

## Last-minute checklist

- [ ] Can I draw name → inode → data and fd → open file description → inode?
- [ ] Can I explain hard vs soft links with inode numbers and link counts?
- [ ] Can I trace `ln`, `rm`, and an open fd through `nlink` 1→2→1→0?
- [ ] Can I write the `myls` loop and `mode_to_string` without looking?
- [ ] Can I explain why `lstat` is required and how `readlink` terminates?
- [ ] Can I write `mymv` with `link`, `unlink`, and the three error messages?
- [ ] Can I explain why the link count is 1 before and after, and 2 in the middle?
- [ ] Can I explain why `mymv` is not `mv`, and what `rename` does better?
- [ ] Can I explain directory link counts and why directory hard links are forbidden?
- [ ] Can I explain permission bits, special bits, and directory `r`/`w`/`x`?
- [ ] Can I name the `readdir`/`readlink`/path traps?
- [ ] Can I debug `EXDEV`, `EPERM`, `EEXIST`, dangling links, and wrong totals?
