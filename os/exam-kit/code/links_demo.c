#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "io_helpers.h"

static void show_stat(const char *label, const char *path, int follow)
{
    struct stat st;
    int rc = follow ? stat(path, &st) : lstat(path, &st);
    if (rc < 0) {
        printf("%-18s %s: %s\n", label, path, strerror(errno));
        return;
    }
    printf("%-18s %s: inode=%lu links=%lu size=%lld%s\n",
           label, path, (unsigned long)st.st_ino,
           (unsigned long)st.st_nlink, (long long)st.st_size,
           S_ISLNK(st.st_mode) ? " (symbolic link)" : "");
}

int main(void)
{
    char dir[] = "/tmp/oslinksXXXXXX";
    if (!mkdtemp(dir)) {
        perror("mkdtemp");
        return EXIT_FAILURE;
    }
    if (chdir(dir) < 0) {
        perror("chdir");
        rmdir(dir);
        return EXIT_FAILURE;
    }

    int fd = open("data.txt", O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0 || write_all(fd, "hello\n", 6) < 0 || close(fd) < 0) {
        perror("create data.txt");
        return EXIT_FAILURE;
    }

    show_stat("original", "data.txt", 1);

    if (link("data.txt", "hard.txt") < 0) {
        perror("link");
        return EXIT_FAILURE;
    }
    show_stat("hard link", "hard.txt", 1);

    if (symlink("data.txt", "soft.txt") < 0) {
        perror("symlink");
        return EXIT_FAILURE;
    }
    show_stat("symlink (lstat)", "soft.txt", 0);
    show_stat("symlink (stat)", "soft.txt", 1);

    char target[256];
    ssize_t n = readlink("soft.txt", target, sizeof target - 1);
    if (n >= 0) {
        target[n] = '\0';
        printf("readlink(soft.txt) = %s\n", target);
    }

    if (unlink("data.txt") < 0) {
        perror("unlink data.txt");
        return EXIT_FAILURE;
    }
    puts("\nAfter unlink(data.txt):");
    show_stat("hard link", "hard.txt", 1);
    show_stat("dangling symlink", "soft.txt", 0);
    show_stat("symlink target", "soft.txt", 1); /* stat follows and fails */

    unlink("hard.txt");
    unlink("soft.txt");
    if (chdir("/") < 0)
        perror("chdir /");
    rmdir(dir);
    return EXIT_SUCCESS;
}
