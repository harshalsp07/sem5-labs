#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>

int main(void)
{
    size_t cap = 128;
    char *buf = malloc(cap);
    if (!buf) {
        perror("malloc");
        return EXIT_FAILURE;
    }

    for (;;) {
        if (getcwd(buf, cap) != NULL) {
            printf("%s\n", buf);
            free(buf);
            return EXIT_SUCCESS;
        }
        if (errno != ERANGE) {
            perror("getcwd");
            free(buf);
            return EXIT_FAILURE;
        }

        size_t next = cap * 2;
        char *p = realloc(buf, next);
        if (!p) {
            perror("realloc");
            free(buf);
            return EXIT_FAILURE;
        }
        buf = p;
        cap = next;
    }
}
