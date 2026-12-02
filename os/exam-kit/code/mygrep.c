#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "io_helpers.h"

#define BUFSZ 4096

static int append_char(char **line, size_t *len, size_t *cap, char ch)
{
    if (*len + 1 >= *cap) {
        size_t next = *cap ? *cap * 2 : 128;
        char *p = realloc(*line, next);
        if (!p)
            return -1;
        *line = p;
        *cap = next;
    }
    (*line)[(*len)++] = ch;
    return 0;
}

static void print_if_match(const char *line, size_t len,
                           const char *needle, int line_no)
{
    char *copy = malloc(len + 1);
    if (!copy) {
        perror("malloc");
        return;
    }
    memcpy(copy, line, len);
    copy[len] = '\0';

    /* Use strstr() instead if the search must be case-sensitive. */
    if (strcasestr(copy, needle) != NULL)
        printf("%d: %s\n", line_no, copy);
    free(copy);
}

int main(int argc, char *argv[])
{
    if (argc != 3) {
        fprintf(stderr, "Usage: %s <word> <file>\n", argv[0]);
        return EXIT_FAILURE;
    }

    int fd = open(argv[2], O_RDONLY);
    if (fd < 0) {
        perror(argv[2]);
        return EXIT_FAILURE;
    }

    char buf[BUFSZ];
    char *line = NULL;
    size_t len = 0, cap = 0;
    int line_no = 1;

    for (;;) {
        ssize_t n = read_retry(fd, buf, sizeof buf);
        if (n < 0) {
            perror("read");
            free(line);
            close(fd);
            return EXIT_FAILURE;
        }
        if (n == 0)
            break;

        for (ssize_t i = 0; i < n; ++i) {
            if (buf[i] == '\n') {
                print_if_match(line ? line : "", len, argv[1], line_no);
                len = 0;
                ++line_no;
            } else if (append_char(&line, &len, &cap, buf[i]) < 0) {
                perror("realloc");
                free(line);
                close(fd);
                return EXIT_FAILURE;
            }
        }
    }

    if (len > 0)  /* final line without a trailing newline */
        print_if_match(line, len, argv[1], line_no);

    free(line);
    if (close(fd) < 0) {
        perror("close");
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
