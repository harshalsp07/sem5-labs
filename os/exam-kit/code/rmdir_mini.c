#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int main(int argc, char *argv[])
{
    if (argc != 2) {
        fprintf(stderr, "Usage: %s <directory>\n", argv[0]);
        return EXIT_FAILURE;
    }

    /* rmdir succeeds only when the directory has no entries other than . and .. */
    if (rmdir(argv[1]) < 0) {
        perror("rmdir");
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
