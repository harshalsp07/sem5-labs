#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

int main(int argc, char *argv[])
{
    if (argc != 3) {
        fprintf(stderr, "Usage: %s <source> <destination>\n", argv[0]);
        return 1;
    }

    const char *src = argv[1];
    const char *dst = argv[2];

    struct stat before;
    if (lstat(src, &before) < 0) {
        perror(src);
        return 1;
    }
    printf("Before: %s inode %lu links %lu\n", src,
           (unsigned long)before.st_ino,
           (unsigned long)before.st_nlink);
    fflush(stdout);

    if (link(src, dst) < 0) {
        if (errno == EEXIST) {
            fprintf(stderr, "mymv: '%s' already exists\n", dst);
        } else if (errno == EXDEV) {
            fprintf(stderr, "mymv: hard links cannot cross file systems\n");
        } else if (errno == EPERM && S_ISDIR(before.st_mode)) {
            fprintf(stderr, "mymv: hard links to directories are not allowed\n");
        } else {
            perror("link");
        }
        return 1;
    }

    if (unlink(src) < 0) {
        perror("unlink");
        fprintf(stderr, "mymv: both names may still exist\n");
        return 1;
    }

    struct stat after;
    if (lstat(dst, &after) < 0) {
        perror(dst);
        return 1;
    }
    printf("After : %s inode %lu links %lu\n", dst,
           (unsigned long)after.st_ino,
           (unsigned long)after.st_nlink);
    printf("Moved '%s' -> '%s' (same inode, no data copied)\n", src, dst);
    return 0;
}
