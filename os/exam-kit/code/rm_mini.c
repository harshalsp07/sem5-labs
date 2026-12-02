#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int main(int argc, char *argv[])
{
    if (argc < 2) {
        fprintf(stderr, "Usage: %s <file>...\n", argv[0]);
        return EXIT_FAILURE;
    }

    int failed = 0;
    for (int i = 1; i < argc; ++i) {
        /* unlink removes one directory entry (name), not the inode itself. */
        if (unlink(argv[i]) < 0) {
            perror(argv[i]);
            failed = 1;
        }
    }
    return failed ? EXIT_FAILURE : EXIT_SUCCESS;
}
