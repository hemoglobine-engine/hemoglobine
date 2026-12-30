// One Ogg Vorbis file that the background worker reads piece by piece, decoded by the vendored libvorbis. The functions are those of `Rt`.
// A file belongs to one thread at a time.
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <vorbis/vorbisfile.h>

// The same numbers as `ogg_problem` in ogg_file.blood.
enum { OGG_FINE, OGG_NOT_OPEN, OGG_EMPTY, OGG_NO_PAGES, OGG_DAMAGED, OGG_CUT_OFF, OGG_NOT_VORBIS, OGG_CHANNELS, OGG_CHANGES, OGG_NO_SOUND, OGG_NOT_READ, OGG_NO_MEMORY };

// The size in which vorbisfile.c looks through a file (CHUNKSIZE).
#define PIECE_BYTES 65536

typedef struct {
    FILE *file;
    OggVorbis_File decoder;
    int channels;
    int is_damaged;
} OggFile;

static size_t read_bytes(void *into, size_t size, size_t count, void *file) { return fread(into, size, count, file); }
static int seek_bytes(void *file, ogg_int64_t offset, int whence) { return fseeko(file, offset, whence); }
static long tell_bytes(void *file) { return ftell(file); }

// It reads the whole file once in pieces and decodes nothing. libogg compares the checksum of each page (RFC 3533, section 6), the pages of a
// stream count up from one to the next, and the last page of a stream carries its end. `place` is the first byte that is wrong.
static int check_pages(FILE *file, uint64_t *place) {
    ogg_sync_state sync;
    ogg_page page;
    uint64_t at = 0, begun = 0, ended = 0;
    int is_lost = 0, problem = OGG_FINE;
    int last_stream = 0;
    long last_number = -1;
    ogg_sync_init(&sync);
    for (;;) {
        long step = ogg_sync_pageseek(&sync, &page);
        if (step < 0) {
            if (!is_lost) *place = at;
            is_lost = 1;
            at += (uint64_t)-step;
        } else if (step > 0) {
            int stream = ogg_page_serialno(&page);
            long number = ogg_page_pageno(&page);
            if (is_lost) { problem = OGG_DAMAGED; break; }
            // A stream that begins has a number of its own, and libvorbisfile finds the streams of a file by that.
            if (last_number >= 0 && stream == last_stream && (ogg_page_bos(&page) || number != last_number + 1)) { *place = at; problem = OGG_DAMAGED; break; }
            begun += ogg_page_bos(&page) != 0;
            ended += ogg_page_eos(&page) != 0;
            last_stream = stream;
            last_number = number;
            at += (uint64_t)step;
        } else {
            char *room = ogg_sync_buffer(&sync, PIECE_BYTES);
            size_t count;
            if (!room) { problem = OGG_NO_MEMORY; break; }
            count = fread(room, 1, PIECE_BYTES, file);
            if (count == 0) {
                if (ferror(file)) problem = OGG_NOT_READ;
                else if (at == 0 && sync.fill == 0) problem = OGG_EMPTY;
                else if (begun == 0) problem = OGG_NO_PAGES;
                // An end page does not excuse a bad page or a partial header in the next link.
                else if (is_lost || ended > begun) problem = OGG_DAMAGED;
                else if (ended < begun || sync.fill > sync.returned) { problem = OGG_CUT_OFF; *place = at; }
                break;
            }
            ogg_sync_wrote(&sync, (long)count);
        }
    }
    ogg_sync_clear(&sync);
    return problem;
}

static int problem_of(int code) {
    switch (code) {
        case OV_ENOTVORBIS: case OV_EVERSION: return OGG_NOT_VORBIS;
        case OV_EREAD: return OGG_NOT_READ;
        case OV_EFAULT: return OGG_NO_MEMORY;
        default: return OGG_DAMAGED;
    }
}

static int check_sound(OggFile *ogg, uint64_t *facts) {
    const vorbis_info *first = ov_info(&ogg->decoder, 0);
    ogg_int64_t frames = ov_pcm_total(&ogg->decoder, -1);
    facts[2] = (uint64_t)first->rate;
    facts[3] = (uint64_t)first->channels;
    if (first->channels < 1 || first->channels > 2) return OGG_CHANNELS;
    // Streams can follow each other in one file. The mixer has one rate for a file.
    for (long i = 1; i < ov_streams(&ogg->decoder); i++) {
        const vorbis_info *next = ov_info(&ogg->decoder, (int)i);
        if (next->rate != first->rate || next->channels != first->channels) return OGG_CHANGES;
    }
    if (frames <= 0) return OGG_NO_SOUND;
    facts[1] = (uint64_t)frames;
    ogg->channels = first->channels;
    return OGG_FINE;
}

void hemoglobine_close_ogg(uint64_t handle) {
    OggFile *ogg = (OggFile *)(uintptr_t)handle;
    ov_clear(&ogg->decoder);
    fclose(ogg->file);
    free(ogg);
}

// The four facts: the problem, the frames, the rate and the channels. For a problem with a place, or with a number of the system, the second fact is that.
uint64_t hemoglobine_open_ogg(const char *path, uint64_t *facts) {
    ov_callbacks calls = { read_bytes, seek_bytes, NULL, tell_bytes };
    OggFile *ogg = calloc(1, sizeof(OggFile));
    int code;
    facts[0] = OGG_NO_MEMORY;
    if (!ogg) return 0;
    ogg->file = fopen(path, "rb");
    if (!ogg->file) {
        facts[0] = OGG_NOT_OPEN;
        facts[1] = (uint64_t)errno;
        free(ogg);
        return 0;
    }
    facts[0] = (uint64_t)check_pages(ogg->file, &facts[1]);
    if (facts[0] == OGG_FINE) {
        rewind(ogg->file);
        code = ov_open_callbacks(ogg->file, &ogg->decoder, NULL, 0, calls);
        facts[0] = (uint64_t)(code < 0 ? problem_of(code) : check_sound(ogg, facts));
    }
    if (facts[0] == OGG_FINE) return (uint64_t)(uintptr_t)ogg;
    // The decoder is all zero after a refusal of its own, and `ov_clear` takes that.
    hemoglobine_close_ogg((uint64_t)(uintptr_t)ogg);
    return 0;
}

int32_t hemoglobine_seek_ogg(uint64_t handle, uint64_t frame) {
    OggFile *ogg = (OggFile *)(uintptr_t)handle;
    ogg->is_damaged = ov_pcm_seek(&ogg->decoder, (ogg_int64_t)frame) != 0;
    return ogg->is_damaged ? -1 : 0;
}

// It writes `frame_count` frames, left and right in turn, or fewer at the end. One channel fills both sides. It answers -1 when the
// decoder cannot go on, after it has given the frames before that place.
int64_t hemoglobine_read_ogg(uint64_t handle, float *out, uint64_t frame_count) {
    OggFile *ogg = (OggFile *)(uintptr_t)handle;
    uint64_t done = 0;
    while (done < frame_count && !ogg->is_damaged) {
        float **sides;
        int stream;
        long count = ov_read_float(&ogg->decoder, &sides, (int)(frame_count - done), &stream);
        if (count == 0) break;
        if (count < 0) { ogg->is_damaged = 1; break; }
        for (long i = 0; i < count; i++) {
            out[2 * (done + (uint64_t)i)] = sides[0][i];
            out[2 * (done + (uint64_t)i) + 1] = sides[ogg->channels - 1][i];
        }
        done += (uint64_t)count;
    }
    return done == 0 && ogg->is_damaged ? -1 : (int64_t)done;
}
