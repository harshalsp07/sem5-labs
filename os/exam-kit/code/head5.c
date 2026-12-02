#include <fcntl.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "io_helpers.h"

#define BUFSZ 4096
#define LINES 5

int main(int argc, char *argv[])
{
    uintmax_t limit = LINES;
    if (argc == 4 && strcmp(argv[1], "-n") == 0) {
        char *end;
        errno = 0;
        limit = strtoumax(argv[2], &end, 10);
        if (argv[2][0] < '0' || argv[2][0] > '9' || *end || errno) {
            fprintf(stderr, "Invalid line count\n");
            return EXIT_FAILURE;
        }
    } else if (argc != 2) {
        fprintf(stderr, "Usage: %s [-n count] <file>\n", argv[0]);
        return EXIT_FAILURE;
    }

    int fd = open(argv[argc - 1], O_RDONLY);
    if (fd < 0) {
        perror(argv[argc - 1]);
        return EXIT_FAILURE;
    }

    char buf[BUFSZ];
    uintmax_t lines = 0;

    while (lines < limit) {
        ssize_t n = read_retry(fd, buf, sizeof buf);
        if (n < 0) {
            perror("read");
            close(fd);
            return EXIT_FAILURE;
        }
        if (n == 0)
            break;

        size_t end = 0;
        while (end < (size_t)n && lines < limit) {
            if (buf[end] == '\n')
                ++lines;
            ++end;
        }

        if (write_all(STDOUT_FILENO, buf, end) < 0) {
            perror("write");
            close(fd);
            return EXIT_FAILURE;
        }
    }

    if (close(fd) < 0) {
        perror("close");
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
