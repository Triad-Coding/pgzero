"""A sound file's length, read from the file itself.

pgzero's Sound.get_length() must answer at once, and a program in a Web Worker
cannot wait on the page to decode audio. So unless the host knows the sound
(host.py, sound_length), the length comes from the file:
for WAV, the size of its audio data and its rate; for Ogg Vorbis, the position
of its last sample. A file in an encoding pygame cannot play either (GSM or MP3
inside a WAV, say) raises, as pygame does, so pgzero explains what it found.
"""
import struct

# WAVE format tags SDL_mixer plays: PCM, MS ADPCM, IEEE float, A-law, mu-law,
# IMA ADPCM, and the extensible header (whose real tag is in its subformat).
WAV_FORMATS = {0x0001, 0x0002, 0x0003, 0x0006, 0x0007, 0x0011}
WAVE_FORMAT_EXTENSIBLE = 0xFFFE


class UnsupportedSound(Exception):
    pass


def length(data):
    """The length in seconds of the sound in `data`, the file's bytes."""
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return _wav_length(data)
    if data[:4] == b"OggS":
        return _ogg_length(data)
    raise UnsupportedSound("not a WAV or Ogg Vorbis file")


def _wav_length(data):
    fmt = data_size = None
    i = 12
    while i + 8 <= len(data):
        cid = data[i:i + 4]
        (size,) = struct.unpack("<I", data[i + 4:i + 8])
        body = data[i + 8:i + 8 + size]
        if cid == b"fmt ":
            fmt = body
        elif cid == b"data":
            data_size = min(size, len(data) - i - 8)
        i += 8 + size + (size & 1)
    if fmt is None or len(fmt) < 16 or data_size is None:
        raise UnsupportedSound("WAV file without its format or data")
    tag, channels, rate, byte_rate, block_align = struct.unpack("<HHIIH", fmt[:14])
    if tag == WAVE_FORMAT_EXTENSIBLE and len(fmt) >= 26:
        (tag,) = struct.unpack("<H", fmt[24:26])
    if tag not in WAV_FORMATS:
        raise UnsupportedSound("WAV audio in format 0x{:04x}".format(tag))
    if not rate:
        raise UnsupportedSound("WAV file with a rate of 0")
    if tag in (0x0002, 0x0011) and len(fmt) >= 20 and block_align and channels:
        # SDL decodes every block whole, so its length counts the samples of
        # each block, not the fact chunk's count.
        (per_block,) = struct.unpack("<H", fmt[18:20])
        blocks, rest = divmod(data_size, block_align)
        header = (7 if tag == 0x0002 else 4) * channels
        extra = 0
        if rest > header:
            extra = (2 if tag == 0x0002 else 1) + (rest - header) * 2 // channels
        return (blocks * per_block + extra) / rate
    if not byte_rate:
        raise UnsupportedSound("WAV file with a byte rate of 0")
    return data_size / byte_rate


def _ogg_length(data):
    # The first page's packet is the Vorbis identification header.
    segments = data[26]
    packet = data[27 + segments:]
    if packet[:7] != b"\x01vorbis":
        raise UnsupportedSound("Ogg file that isn't Vorbis")
    (rate,) = struct.unpack("<I", packet[12:16])
    last = data.rfind(b"OggS")
    if not rate or last < 0 or last + 14 > len(data):
        raise UnsupportedSound("Ogg Vorbis file without a rate or a last page")
    (granule,) = struct.unpack("<q", data[last + 6:last + 14])
    return max(granule, 0) / rate
