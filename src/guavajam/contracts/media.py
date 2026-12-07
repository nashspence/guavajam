"""Core media declarations, byte inspection and bounded source verification promises."""
from .behavior import Obligation, obligation_map

OBLIGATIONS = obligation_map(
    Obligation('media.declaration', 'Strict bounded media declaration',
        ('Decoding the JSON body of a guavajam-media source fence.',),
        'Require a JSON object within the declared UTF-8 byte bound, rejecting duplicate members and '
        'nonfinite constants. Require exactly the declared required fields plus permitted video fields. '
        'Every value is a nonempty, trimmed, single-line string without C0 or DEL controls. The kind '
        'must be declared; the id and local transcript fragment must match the slug grammar. Bound '
        'the title and reject a title beginning with an opening angle bracket. No schema field is accepted.',
        (('maximum_bytes',8192),('required_fields',('kind','id','src','title','transcript')),
         ('video_fields',('poster','captions','language','label','sound')),
         ('kinds',('audio','video')),('maximum_title_characters',300),
         ('slug_pattern',r'[a-z][a-z0-9]*(?:-[a-z0-9]+)*\Z'))),
    Obligation('media.locators', 'Media locators under the approved asset origin',
        ('Checking a media or related image/caption URL against an already approved asset origin.',),
        'Require a bounded literal string that exactly joins the canonical HTTPS origin and its '
        'path, with no credentials, port, query or fragment. Use the shared asset path prefix, a '
        'lowercase 64-character hexadecimal SHA-256 digest and a declared locator extension. The '
        'caller must also permit that extension for the selected role. The separate asset policy '
        'owns origin approval; a URL does not prove matching bytes or delivery.',
        (('maximum_url_characters',600),
         ('extensions',('mp3','mp4','vtt','png','jpg','jpeg','webp','svg')))),
    Obligation('media.audio', 'Audio declaration profile',
        ('Validating a declaration whose kind is audio.',),
        'Require a source URL with a declared audio extension and reject every video-specific field. '
        'The separately checked transcript is required even when the recording contains no speech.',
        (('source_extensions',('mp3',)),)),
    Obligation('media.video', 'Video poster, sound and caption profile',
        ('Validating a declaration whose kind is video.',),
        'Require the declared video source type and a poster in the permitted raster types. Apply '
        'the declared sound default and permit only declared sound profiles. Sound present requires '
        'all caption fields; sound none forbids all of them. A caption URL uses the declared caption '
        'type, its language matches the declared grammar, and its label obeys the character bound.',
        (('source_extensions',('mp4',)),('poster_extensions',('png','jpg','jpeg','webp')),
         ('sound_profiles',('present','none')),('default_sound','present'),
         ('caption_fields',('captions','language','label')),('caption_extensions',('vtt',)),
         ('language_pattern',r'[a-zA-Z]{2,8}(?:-[a-zA-Z0-9]{1,8})*\Z'),
         ('maximum_label_characters',80))),
    Obligation('media.passages', 'Explicit media and transcript source passages',
        ('Collecting media declarations from a parsed source document.',),
        'Accept only top-level code fences with exactly the declared single class and no identifier '
        'or attributes; nested or decorated matching fences fail. Bound declarations per document '
        'and require unique media ids. Each id and transcript names a distinct explicit source anchor. '
        'The transcript anchor immediately precedes a heading and its section contains visible '
        'ordinary prose before a same-level or higher-level heading; a code-only section is insufficient.',
        (('fence_class','guavajam-media'),('maximum_declarations',32))),
    Obligation('media.containers', 'Real MP3 and H.264/AAC container inspection',
        ('Inspecting MP3/MP4 bytes or a verified pinned representation without transcoding.',),
        'Open the selected native container with the declared restricted decoder options. MP3 has '
        'exactly one audio track using a declared MPEG audio codec. MP4 has exactly one declared '
        'video-codec track, at most one declared audio-codec track and no other track types. Its '
        'audio-track presence must agree with an explicitly selected sound profile. Decode at least '
        'one frame from every track; empty or undecodable tracks fail. Container errors become a '
        'bounded validation error. This probe does not claim exhaustive decoding of the recording.',
        (('mp3_codecs',('mp3','mp3float')),('video_codec','h264'),('audio_codec','aac'),
         ('decoder_options',(('enable_drefs','0'),('use_absolute_path','0'),('protocol_whitelist','file,pipe'))))),
    Obligation('media.decode-bounds', 'Decoded media track bounds',
        ('Inspecting native audio/video stream properties.',),
        'Reject a video stream whose frame width times height exceeds the declared pixel bound. '
        'Reject audio above the declared sample rate or channel count before decoding track frames.',
        (('maximum_frame_pixels',40_000_000),('maximum_sample_rate',192000),('maximum_channels',8))),
    Obligation('media.captions', 'Plain timed WebVTT cues',
        ('Inspecting a caption asset as WebVTT.',),
        'Require strict UTF-8 text with the declared LF header and no NUL or carriage return. '
        'Each cue may have an identifier before its exact declared timestamp line and must contain '
        'nonempty plain text with no angle brackets. Start times are nondecreasing and each end '
        'is strictly later than its start; overlapping cues are permitted. Require at least one cue.',
        (('header','WEBVTT\n\n'),
         ('timestamp_pattern',r'(\d{2,}):([0-5]\d):([0-5]\d)\.(\d{3}) --> (\d{2,}):([0-5]\d):([0-5]\d)\.(\d{3})\Z'))),
    Obligation('media.budgets', 'Distinct media byte accounting',
        ('Verifying media, poster and caption references for a source edition.',),
        'Bound each MP3/MP4 object by the declared media size and each poster/caption by the small '
        'object size. Count each distinct URL once toward the edition byte budget and require a '
        'positive integer verified size. Reusing one video URL with conflicting sound profiles fails. '
        'Small-object inspection reads at most its declared bound plus one byte; image validation '
        'additionally applies the independently owned asset profile.',
        (('maximum_media_bytes',20*1024**3),('maximum_total_bytes',200*1024**3),
         ('maximum_small_bytes',10*1024*1024))),
    Obligation('media.delivery', 'Complete hashed media delivery before codec probing',
        ('Verifying an anonymous media source through the shared pinned HTTPS transport.',),
        'Require the declared success status, an extension-matching normalized MIME type and a '
        'nonempty complete object whose streaming SHA-256 equals its source locator. MP3/MP4 '
        'responses must advertise byte ranges. Use the declared full-object deadline and shared '
        'bounded response-chunk checks. Inspect posters/captions from bounded memory; inspect '
        'recordings through separately bounded range reads pinned to the full response ETag. '
        'No upload, storage login, transcoding or publication mutation occurs.',
        (('mime_types',(('mp3','audio/mpeg'),('mp4','video/mp4'),('vtt','text/vtt'))),
         ('timeout_seconds',1800),('success_status',200))),
    Obligation('media.probe', 'Pinned bounded codec range reads',
        ('Seeking and reading a recording whose complete digest has already been verified.',),
        'Require a strong representation validator under the shared object-store rule. Reject '
        'unbounded reads, unsupported seeks and negative resulting positions; reads at or after EOF are empty. Fetch '
        'aligned blocks within the declared cumulative byte bound and retain at most the declared '
        'LRU cache size. Every range response has the declared status, exact MIME, Content-Range, '
        'selected representation header and byte count. Re-reading an evicted block consumes '
        'the fetch budget again. Keep the independent per-request deadline.',
        (('block_bytes',1024*1024),('cache_blocks',4),('maximum_probe_bytes',64*1024*1024),
         ('timeout_seconds',60),('success_status',206))),
)
