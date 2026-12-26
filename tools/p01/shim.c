#include "p01.h"
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

static uint8_t *cache_in = NULL;
static size_t cache_in_len = 0;
static uint8_t *cache_out = NULL;
static size_t cache_out_len = 0;
static uint64_t executions = 0;

static int same(const uint8_t *a, size_t an, const uint8_t *b, size_t bn) {
    return an == bn && (an == 0 || memcmp(a, b, an) == 0);
}

int32_t bse_invoke_v1(const uint8_t *input, size_t input_len,
                      uint8_t *output, size_t output_cap,
                      size_t *written_or_required) {
    if (cache_in && same(input, input_len, cache_in, cache_in_len)) {
        if (written_or_required) {
            *written_or_required = cache_out_len;
        }
        if (output_cap < cache_out_len) {
            return 1;
        }
        if (cache_out_len && output) {
            memcpy(output, cache_out, cache_out_len);
        }
        return 0;
    }

    uint8_t *scratch = NULL;
    size_t scratch_cap = input_len;
    if (scratch_cap) {
        scratch = malloc(scratch_cap);
        if (!scratch) {
            return 3;
        }
    }
    uint64_t required = 0;
    executions += 1;
    int32_t status = bse_invoke_blood(input, input_len, scratch, scratch_cap, &required, 1);
    if (status != 0) {
        executions -= 1;
        free(scratch);
        return status;
    }

    free(cache_in);
    free(cache_out);
    cache_in = NULL;
    cache_out = NULL;
    cache_in_len = input_len;
    cache_out_len = (size_t)required;
    if (input_len) {
        cache_in = malloc(input_len);
        if (!cache_in) {
            free(scratch);
            return 3;
        }
        memcpy(cache_in, input, input_len);
    }
    if (cache_out_len) {
        cache_out = malloc(cache_out_len);
        if (!cache_out) {
            free(scratch);
            return 3;
        }
        memcpy(cache_out, scratch, cache_out_len);
    }
    free(scratch);

    if (written_or_required) {
        *written_or_required = cache_out_len;
    }
    if (output_cap < cache_out_len) {
        return 1;
    }
    if (cache_out_len && output) {
        memcpy(output, cache_out, cache_out_len);
    }
    return 0;
}

uint64_t bse_invoke_executions(void) {
    return executions;
}
