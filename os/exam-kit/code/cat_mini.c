#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

#include "io_helpers.h"

#define BUFSZ 4096

int main(int argc, char *argv[])
{
    if (argc != 2) {
        fprintf(stderr, "Usage: %s <file>\n", argv[0]);
        return EXIT_FAILURE;
    }

    int fd = open(argv[1], O_RDONLY);
    if (fd < 0) {
        perror(argv[1]);
        return EXIT_FAILURE;
    }

    char buf[BUFSZ];
    for (;;) {
        ssize_t n = read_retry(fd, buf, sizeof buf);
        if (n < 0) {
            perror("read");
            close(fd);
            return EXIT_FAILURE;
        }
        if (n == 0)
            break;
        if (write_all(STDOUT_FILENO, buf, (size_t)n) < 0) {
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
