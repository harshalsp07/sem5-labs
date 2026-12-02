#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/stat.h>
#include <unistd.h>

int main(int argc, char *argv[])
{
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <file>...\n", argv[0]);
        return EXIT_FAILURE;
    }

    int failed = 0;
    for (int i = 1; i < argc; ++i) {
        /* No O_TRUNC: touch must not erase an existing file. */
        int fd = open(argv[i], O_WRONLY | O_CREAT, 0644);
        if (fd < 0) {
            perror(argv[i]);
            failed = 1;
            continue;
        }

        /* NULL times means "now" for both atime and mtime. */
        if (futimens(fd, NULL) < 0) {
            perror("futimens");
            failed = 1;
        }
        if (close(fd) < 0) {
            perror("close");
            failed = 1;
        }
    }
    return failed ? EXIT_FAILURE : EXIT_SUCCESS;
}
