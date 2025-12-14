#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <inttypes.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/types.h>
#include <termios.h>
#include <time.h>
#include <unistd.h>
#include <stddef.h>

#define MAVLINK_USE_MESSAGE_INFO
#include "mavlink/common/mavlink.h"
#include "mavlink/mavlink_get_info.h"

static speed_t baud_to_constant(int baudrate) {
    switch (baudrate) {
        case 9600: return B9600;
        case 19200: return B19200;
        case 38400: return B38400;
        case 57600: return B57600;
        case 115200: return B115200;
        case 230400: return B230400;
#ifdef B460800
        case 460800: return B460800;
#endif
#ifdef B921600
        case 921600: return B921600;
#endif
        default:
            return 0;
    }
}

static int configure_serial(int fd, int baudrate) {
    struct termios tio;
    if (tcgetattr(fd, &tio) != 0) {
        perror("tcgetattr");
        return -1;
    }

    cfmakeraw(&tio);
    tio.c_cflag |= (CLOCAL | CREAD);
    tio.c_cflag &= ~CRTSCTS;

    speed_t baud = baud_to_constant(baudrate);
    if (baud == 0) {
        fprintf(stderr, "Unsupported baudrate %d\n", baudrate);
        return -1;
    }

    if (cfsetispeed(&tio, baud) != 0 || cfsetospeed(&tio, baud) != 0) {
        perror("cfset[io]speed");
        return -1;
    }

    if (tcsetattr(fd, TCSANOW, &tio) != 0) {
        perror("tcsetattr");
        return -1;
    }

    return 0;
}

static size_t field_type_size(mavlink_message_type_t type) {
    switch (type) {
        case MAVLINK_TYPE_CHAR:
        case MAVLINK_TYPE_UINT8_T:
        case MAVLINK_TYPE_INT8_T:
            return 1;
        case MAVLINK_TYPE_UINT16_T:
        case MAVLINK_TYPE_INT16_T:
            return 2;
        case MAVLINK_TYPE_UINT32_T:
        case MAVLINK_TYPE_INT32_T:
        case MAVLINK_TYPE_FLOAT:
            return 4;
        case MAVLINK_TYPE_UINT64_T:
        case MAVLINK_TYPE_INT64_T:
        case MAVLINK_TYPE_DOUBLE:
            return 8;
        default:
            return 0;
    }
}

static void print_scalar_value(mavlink_message_type_t type, const uint8_t *data) {
    switch (type) {
        case MAVLINK_TYPE_CHAR: {
            char value = 0;
            memcpy(&value, data, sizeof(value));
            if (isprint((unsigned char)value)) {
                printf("'%c'", value);
            } else {
                printf("0x%02X", (unsigned char)value);
            }
            break;
        }
        case MAVLINK_TYPE_UINT8_T: {
            uint8_t value = 0;
            memcpy(&value, data, sizeof(value));
            printf("%" PRIu8, value);
            break;
        }
        case MAVLINK_TYPE_INT8_T: {
            int8_t value = 0;
            memcpy(&value, data, sizeof(value));
            printf("%" PRId8, value);
            break;
        }
        case MAVLINK_TYPE_UINT16_T: {
            uint16_t value = 0;
            memcpy(&value, data, sizeof(value));
            printf("%" PRIu16, value);
            break;
        }
        case MAVLINK_TYPE_INT16_T: {
            int16_t value = 0;
            memcpy(&value, data, sizeof(value));
            printf("%" PRId16, value);
            break;
        }
        case MAVLINK_TYPE_UINT32_T: {
            uint32_t value = 0;
            memcpy(&value, data, sizeof(value));
            printf("%" PRIu32, value);
            break;
        }
        case MAVLINK_TYPE_INT32_T: {
            int32_t value = 0;
            memcpy(&value, data, sizeof(value));
            printf("%" PRId32, value);
            break;
        }
        case MAVLINK_TYPE_UINT64_T: {
            uint64_t value = 0;
            memcpy(&value, data, sizeof(value));
            printf("%" PRIu64, value);
            break;
        }
        case MAVLINK_TYPE_INT64_T: {
            int64_t value = 0;
            memcpy(&value, data, sizeof(value));
            printf("%" PRId64, value);
            break;
        }
        case MAVLINK_TYPE_FLOAT: {
            float value = 0.0f;
            memcpy(&value, data, sizeof(value));
            printf("%f", value);
            break;
        }
        case MAVLINK_TYPE_DOUBLE: {
            double value = 0.0;
            memcpy(&value, data, sizeof(value));
            printf("%lf", value);
            break;
        }
    }
}

static void print_field(const mavlink_message_t *msg, const mavlink_field_info_t *field) {
    const uint8_t *payload = (const uint8_t *)_MAV_PAYLOAD(msg);
    size_t type_sz = field_type_size(field->type);
    if (type_sz == 0) {
        printf("  %s: <unsupported type>\n", field->name);
        return;
    }

    printf("  %s: ", field->name);

    if (field->array_length > 0 && field->type == MAVLINK_TYPE_CHAR) {
        size_t len = field->array_length;
        char *buffer = calloc(len + 1, 1);
        if (buffer == NULL) {
            printf("<oom>\n");
            return;
        }
        memcpy(buffer, payload + field->wire_offset, len);
        buffer[len] = '\0';
        while (len > 0 && (buffer[len - 1] == '\0' || buffer[len - 1] == ' ')) {
            buffer[len - 1] = '\0';
            --len;
        }
        printf("\"%s\"\n", buffer);
        free(buffer);
        return;
    }

    unsigned count = field->array_length > 0 ? field->array_length : 1;
    if (count > 1) {
        printf("[");
    }
    for (unsigned i = 0; i < count; ++i) {
        if (i > 0) {
            printf(", ");
        }
        const uint8_t *data = payload + field->wire_offset + type_sz * i;
        print_scalar_value(field->type, data);
    }
    if (count > 1) {
        printf("]");
    }
    printf("\n");
}

static void print_odometry(const mavlink_message_t *msg) {
    const mavlink_message_info_t *info = mavlink_get_message_info_by_id(msg->msgid);
    if (info == NULL) {
        printf("Message %u metadata unavailable\n", msg->msgid);
        return;
    }

    struct timespec ts;
    clock_gettime(CLOCK_REALTIME, &ts);
    printf("----- %s (ID %u) @ %lld.%09ld -----\n", info->name, info->msgid,
           (long long)ts.tv_sec, ts.tv_nsec);
    for (unsigned i = 0; i < info->num_fields; ++i) {
        print_field(msg, &info->fields[i]);
    }
    fflush(stdout);
}

static void usage(const char *prog) {
    fprintf(stderr, "Usage: %s <tty path> [baudrate]\n", prog);
    fprintf(stderr, "Example: %s /dev/ttyUSB0 115200\n", prog);
}

int main(int argc, char **argv) {
    if (argc < 2) {
        usage(argv[0]);
        return EXIT_FAILURE;
    }

    const char *tty_path = argv[1];
    int baudrate = (argc >= 3) ? atoi(argv[2]) : 57600;
    if (baudrate <= 0) {
        fprintf(stderr, "Invalid baudrate %d\n", baudrate);
        return EXIT_FAILURE;
    }

    int fd = open(tty_path, O_RDONLY | O_NOCTTY);
    if (fd < 0) {
        fprintf(stderr, "Failed to open %s: %s\n", tty_path, strerror(errno));
        return EXIT_FAILURE;
    }

    if (configure_serial(fd, baudrate) != 0) {
        close(fd);
        return EXIT_FAILURE;
    }

    printf("Listening on %s @ %d baud for MAVLink ODOMETRY (331) messages\n", tty_path, baudrate);
    fflush(stdout);

    mavlink_status_t status = {0};
    mavlink_message_t message;
    uint8_t buffer[512];

    while (true) {
        ssize_t n = read(fd, buffer, sizeof(buffer));
        if (n < 0) {
            if (errno == EINTR) {
                continue;
            }
            fprintf(stderr, "Read error: %s\n", strerror(errno));
            break;
        }
        if (n == 0) {
            continue;
        }
        for (ssize_t i = 0; i < n; ++i) {
            mavlink_framing_t result = mavlink_parse_char(MAVLINK_COMM_0, buffer[i], &message, &status);
            if (result == MAVLINK_FRAMING_OK && message.msgid == MAVLINK_MSG_ID_ODOMETRY) {
                print_odometry(&message);
            }
        }
    }

    close(fd);
    return EXIT_FAILURE;
}
