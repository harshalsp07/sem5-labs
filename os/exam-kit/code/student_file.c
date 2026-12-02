#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "io_helpers.h"

#define BUFSZ 256

int main(void)
{
    const char *path = "student.txt";
    const char *text =
        "Name: Your Name\n"
        "Roll No: B24CS016\n"
        "Course: B.Tech.\n"
        "Subject: Operating System\n";

    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0644);
    if (fd < 0) {
        perror("open for write");
        return EXIT_FAILURE;
    }
    if (write_all(fd, text, strlen(text)) < 0) {
        perror("write");
        close(fd);
        return EXIT_FAILURE;
    }
    if (close(fd) < 0) {
        perror("close");
        return EXIT_FAILURE;
    }

    fd = open(path, O_RDONLY);
    if (fd < 0) {
        perror("open for read");
        return EXIT_FAILURE;
    }

    printf("Contents of %s:\n", path);
    fflush(stdout);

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
            perror("write stdout");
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
