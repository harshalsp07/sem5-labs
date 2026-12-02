#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

#include "io_helpers.h"

#define BUFSZ 4096

static int same_file(int a, int b)
{
    struct stat sa, sb;
    if (fstat(a, &sa) < 0 || fstat(b, &sb) < 0)
        return -1;
    return sa.st_dev == sb.st_dev && sa.st_ino == sb.st_ino;
}

int main(int argc, char *argv[])
{
    if (argc != 3) {
        fprintf(stderr, "Usage: %s <source> <destination>\n", argv[0]);
        return EXIT_FAILURE;
    }

    int in = open(argv[1], O_RDONLY);
    if (in < 0) {
        perror(argv[1]);
        return EXIT_FAILURE;
    }

    /*
     * Open without O_TRUNC first. If source and destination are the same
     * inode, truncating would destroy the source before it is copied.
     */
    int out = open(argv[2], O_WRONLY | O_CREAT, 0644);
    if (out < 0) {
        perror(argv[2]);
        close(in);
        return EXIT_FAILURE;
    }

    int same = same_file(in, out);
    if (same < 0) {
        perror("fstat");
        close(in);
        close(out);
        return EXIT_FAILURE;
    }
    if (same) {
        fprintf(stderr, "%s and %s are the same file\n", argv[1], argv[2]);
        close(in);
        close(out);
        return EXIT_FAILURE;
    }

    if (ftruncate(out, 0) < 0) {
        perror("ftruncate");
        close(in);
        close(out);
        return EXIT_FAILURE;
    }

    char buf[BUFSZ];
    for (;;) {
        ssize_t n = read_retry(in, buf, sizeof buf);
        if (n < 0) {
            perror("read");
            close(in);
            close(out);
            return EXIT_FAILURE;
        }
        if (n == 0)
            break;
        if (write_all(out, buf, (size_t)n) < 0) {
            perror("write");
            close(in);
            close(out);
            return EXIT_FAILURE;
        }
    }

    if (close(in) < 0 || close(out) < 0) {
        perror("close");
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
