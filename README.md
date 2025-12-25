# MIDI Analysis and Strudel Converter

This project contains tools for parsing MIDI files and converting them to Strudel.cc code.

## Tools

### 1. parse_midi.py - MIDI Track Analyzer

Parses MIDI files and automatically identifies melody, bass, and drums tracks.

#### Usage
```bash
python3 parse_midi.py <midi_file>
```

#### Example
```bash
python3 parse_midi.py Yazoo.mid
```

#### What it does
- Parses the MIDI file structure
- Analyzes each track's characteristics (pitch range, note count, etc.)
- Identifies:
  - 🎵 **Melody** - Tracks with higher pitch, good variation, and substantial notes
  - 🎸 **Bass** - Tracks with low pitch, limited range, and rhythmic patterns
  - 🥁 **Drums** - Tracks on channel 10, very low pitch, minimal pitch variation
- Shows the first 50 notes of the identified melody

#### Scoring System

**Melody:**
- Higher pitch (above middle C) - helps identify lead instruments
- Good pitch variation (>1 octave) - melodies move around
- High register (>72 MIDI note) - often in upper range
- Substantial note count

**Bass:**
- Low pitch (<50 MIDI note) - below D3
- Limited range (<2 octaves) - bass stays in lower register
- Many notes - often rhythmic/repetitive
- Bass instrument programs (32-39)

**Drums:**
- MIDI channel 10 - standard drums channel
- Very low pitch (<45 MIDI note)
- Minimal pitch variation (<5 semitones)
- Few unique notes - drums use limited set
- Percussion instruments (programs 112-127)

---

### 2. convert_to_strudel.py - MIDI to Strudel Converter

Converts individual MIDI tracks to Strudel.cc code format.

#### Usage

**See Available Tracks:**
```bash
python3 convert_to_strudel.py
```

This displays all tracks with their properties.

**Convert a Specific Track:**
```bash
python3 convert_to_strudel.py <track_number>
```

**Example:**
```bash
python3 convert_to_strudel.py 2    # Convert track 2
python3 convert_to_strudel.py 4    # Convert track 4
```

**Convert Track from Different MIDI File:**
```bash
python3 convert_to_strudel.py <track_number> <midi_file>
```

**Example:**
```bash
python3 convert_to_strudel.py 2 myfile.mid
```

#### Output Format

The script generates multiple Strudel.cc code variations:

1. **Basic note sequence** - Simple note pattern
2. **With sound** - Using sawtooth synth
3. **With rhythm pattern** - Pattern modifications
4. **With effects** - Low-pass filter and reverb
5. **Compact version** - Pattern cycling with stack()
6. **Musical version** - Dynamic filter and envelope control

#### Using the Output

Copy any generated code snippet and paste directly into **https://strudel.cc** to hear the track played back.

---

## Workflow Example

### Step 1: Identify Tracks
```bash
python3 parse_midi.py Yazoo.mid
```

Output shows:
- 🎵 MELODY: Track 4 (Lead 4 chiff, 290 notes)
- 🎸 BASS: Track 6 (255 notes)
- 🥁 DRUMS: Track 6 (255 notes)

### Step 2: Convert to Strudel
```bash
python3 convert_to_strudel.py 4    # Convert the melody
```

### Step 3: Play in Strudel
Copy the generated code to https://strudel.cc and enjoy!

---

## Examples from Yazoo.mid

### Track 1 (Chords/Harmony - 280 notes)
- Rich chord progressions
- Contains 4-note chords like `[as4,cs5,f5,as3]`
- Harmonic foundation

### Track 2 (Bass Line - 310 notes)
- Lead 2 (sawtooth) synth
- Alternating bass pattern: `as3 gs3 as3 gs3...`
- Contains octave jumps: `[as3,as4]`

### Track 4 (Melody - 290 notes) ⭐
- Lead 4 (chiff) synth
- Identified as main melody
- Melodic runs: `gs4 cs5 c5 as4 f4...`
- Higher register (avg 73.8 MIDI)

### Track 6 (Drums - 255 notes)
- Very low notes (C2, C#2)
- Minimal pitch variation (1 semitone)
- Rhythmic pattern

---

## Tips

- Use `parse_midi.py` first to identify which tracks are melody/bass/drums
- Start with the melody track for the most interesting patterns
- Track 6 (drums) works best with percussion sounds in Strudel
- Experiment with different synths: `s("triangle")`, `s("square")`, `s("fm")`, etc.
- Combine multiple tracks in Strudel using `stack()`

---

## Requirements

- Python 3.6+
- No external dependencies (uses only standard library)

## Files

- `parse_midi.py` - Analyze MIDI files, identify melody/bass/drums
- `convert_to_strudel.py` - Convert tracks to Strudel.cc code
- `Yazoo.mid` - Example MIDI file
- `README.md` - This file

