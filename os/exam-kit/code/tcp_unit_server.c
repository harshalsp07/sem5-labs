#include <arpa/inet.h>
#include <math.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#include "net_helpers.h"

#define PORT 8080
#define LINE_MAX 1024

static void make_response(const char *line, char *out, size_t cap)
{
    char op[32], extra;
    double x, y;

    /* The %c catches a third token such as "250 junk". */
    int fields = sscanf(line, "%31s %lf %c", op, &x, &extra);
    if (fields != 2 || !isfinite(x)) {
        snprintf(out, cap, "ERR bad request");
        return;
    }

    if (strcmp(op, "CM_TO_M") == 0) {
        y = x / 100.0;
        snprintf(out, cap, "%g cm = %.2f m", x, y);
    } else if (strcmp(op, "M_TO_KM") == 0) {
        y = x / 1000.0;
        snprintf(out, cap, "%g m = %.2f km", x, y);
    } else if (strcmp(op, "C_TO_F") == 0) {
        y = x * 9.0 / 5.0 + 32.0;
        snprintf(out, cap, "%g C = %.2f F", x, y);
    } else if (strcmp(op, "KG_TO_G") == 0) {
        y = x * 1000.0;
        snprintf(out, cap, "%g kg = %.2f g", x, y);
    } else {
        snprintf(out, cap, "ERR unknown operation");
    }
}

int main(void)
{
    int server = socket(AF_INET, SOCK_STREAM, 0);
    if (server < 0) {
        perror("socket");
        return EXIT_FAILURE;
    }

    int one = 1;
    if (setsockopt(server, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one) < 0) {
        perror("setsockopt");
        close(server);
        return EXIT_FAILURE;
    }

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof addr);
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_ANY);
    addr.sin_port = htons(PORT);

    if (bind(server, (struct sockaddr *)&addr, sizeof addr) < 0) {
        perror("bind");
        close(server);
        return EXIT_FAILURE;
    }
    if (listen(server, 5) < 0) {
        perror("listen");
        close(server);
        return EXIT_FAILURE;
    }

    printf("Unit converter listening on port %d\n", PORT);
    fflush(stdout);

    for (;;) {
        struct sockaddr_in peer;
        socklen_t peer_len = sizeof peer;
        int client;
        do {
            client = accept(server, (struct sockaddr *)&peer, &peer_len);
        } while (client < 0 && errno == EINTR);

        if (client < 0) {
            perror("accept");
            continue;
        }

        char host[INET_ADDRSTRLEN];
        if (!inet_ntop(AF_INET, &peer.sin_addr, host, sizeof host))
            snprintf(host, sizeof host, "?");
        printf("Client connected: %s:%d\n", host, ntohs(peer.sin_port));
        fflush(stdout);

        for (;;) {
            char line[LINE_MAX];
            int r = recv_line(client, line, sizeof line);
            if (r == 0) {
                printf("Client disconnected\n");
                break;
            }
            if (r == -1) {
                printf("Connection ended mid-line\n");
                break;
            }
            if (r == -2) {
                if (send_line(client, "ERR request too long") < 0)
                    break;
                continue;
            }

            if (strcmp(line, "EXIT") == 0) {
                send_line(client, "Session terminated");
                break;
            }

            char response[LINE_MAX];
            make_response(line, response, sizeof response);
            if (send_line(client, response) < 0) {
                printf("Could not send response\n");
                break;
            }
            printf("Request: %s -> %s\n", line, response);
            fflush(stdout);
        }

        close(client);
        printf("Waiting for a new client...\n");
        fflush(stdout);
    }
}
