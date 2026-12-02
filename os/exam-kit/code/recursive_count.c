#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>

/* Skip dot entries; never follow symlinks; count regular directory entries. */
static int walk(int fd, uintmax_t *count, uintmax_t *bytes)
{
    DIR *d = fdopendir(fd);
    if (!d) { perror("fdopendir"); close(fd); return -1; }
    int rc = 0;
    for (;;) {
        errno = 0;
        struct dirent *e = readdir(d);
        if (!e) {
            if (errno) { perror("readdir"); rc = -1; }
            break;
        }
        if (e->d_name[0] == '.') continue;
        struct stat st;
        if (fstatat(fd, e->d_name, &st, AT_SYMLINK_NOFOLLOW) < 0) {
            perror(e->d_name);
            rc = -1;
        } else if (S_ISREG(st.st_mode)) {
            ++*count;
            *bytes += (uintmax_t)st.st_size;
        } else if (S_ISDIR(st.st_mode)) {
            int sub = openat(fd, e->d_name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
            if (sub < 0) { perror(e->d_name); rc = -1; }
            else if (walk(sub, count, bytes) < 0) rc = -1;
        }
    }
    if (closedir(d) < 0) { perror("closedir"); rc = -1; }
    return rc;
}

int main(int argc, char **argv)
{
    if (argc > 2) {
        fprintf(stderr, "Usage: %s [directory]\n", argv[0]);
        return 1;
    }
    int fd = open(argc == 2 ? argv[1] : ".", O_RDONLY | O_DIRECTORY | O_NOFOLLOW);
    if (fd < 0) { perror("open directory"); return 1; }
    uintmax_t count = 0, bytes = 0;
    if (walk(fd, &count, &bytes) < 0) return 1;
    printf("%ju regular entries, %ju bytes\n", count, bytes);
    return 0;
}
