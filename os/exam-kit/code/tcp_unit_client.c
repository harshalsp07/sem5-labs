#include <arpa/inet.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#include "net_helpers.h"

#define PORT 8080
#define LINE_MAX 1024

int main(int argc, char *argv[])
{
    if (argc != 2) {
        fprintf(stderr, "Usage: %s <server-ip>\n", argv[0]);
        return EXIT_FAILURE;
    }

    int sock = socket(AF_INET, SOCK_STREAM, 0);
    if (sock < 0) {
        perror("socket");
        return EXIT_FAILURE;
    }

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof addr);
    addr.sin_family = AF_INET;
    addr.sin_port = htons(PORT);
    if (inet_pton(AF_INET, argv[1], &addr.sin_addr) != 1) {
        fprintf(stderr, "Invalid IPv4 address: %s\n", argv[1]);
        close(sock);
        return EXIT_FAILURE;
    }

    if (connect(sock, (struct sockaddr *)&addr, sizeof addr) < 0) {
        perror("connect");
        close(sock);
        return EXIT_FAILURE;
    }

    printf("Connected.\n");
    printf("Commands: CM_TO_M, M_TO_KM, C_TO_F, KG_TO_G, EXIT\n");

    for (;;) {
        char line[LINE_MAX];
        printf("> ");
        fflush(stdout);
        if (!fgets(line, sizeof line, stdin))
            break;

        line[strcspn(line, "\r\n")] = '\0';
        if (line[0] == '\0')
            continue;

        if (send_line(sock, line) < 0) {
            perror("send");
            break;
        }

        char response[LINE_MAX];
        int r = recv_line(sock, response, sizeof response);
        if (r == 1) {
            printf("%s\n", response);
        } else if (r == 0) {
            printf("Server closed the connection.\n");
            break;
        } else {
            printf("Bad response or connection error.\n");
            break;
        }

        if (strcmp(line, "EXIT") == 0)
            break;
    }

    close(sock);
    return EXIT_SUCCESS;
}
