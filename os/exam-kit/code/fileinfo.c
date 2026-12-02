#include <ctype.h>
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
    long long bytes = 0, lines = 0, words = 0;
    int in_word = 0;

    for (;;) {
        ssize_t n = read_retry(fd, buf, sizeof buf);
        if (n < 0) {
            perror("read");
            close(fd);
            return EXIT_FAILURE;
        }
        if (n == 0)
            break;

        bytes += n;
        for (ssize_t i = 0; i < n; ++i) {
            unsigned char ch = (unsigned char)buf[i];
            if (ch == '\n')
                ++lines;
            if (isspace(ch)) {
                in_word = 0;
            } else if (!in_word) {
                in_word = 1;
                ++words;
            }
        }
    }

    if (close(fd) < 0) {
        perror("close");
        return EXIT_FAILURE;
    }

    printf("File: %s\n", argv[1]);
    printf("Lines: %lld\n", lines);
    printf("Words: %lld\n", words);
    printf("Bytes: %lld\n", bytes);
    printf("Readable: %s\n", access(argv[1], R_OK) == 0 ? "Yes" : "No");
    printf("Writable: %s\n", access(argv[1], W_OK) == 0 ? "Yes" : "No");
    return EXIT_SUCCESS;
}
