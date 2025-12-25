#!/usr/bin/env python3
"""
MIDI Parser to identify melody from Yazoo.mid
No external dependencies - uses only Python standard library
"""

import struct
import sys

class MIDIParser:
    def __init__(self, filename):
        self.filename = filename
        self.tracks = []
        self.format_type = 0
        self.num_tracks = 0
        self.ticks_per_beat = 0
        
    def parse(self):
        with open(self.filename, 'rb') as f:
            # Read header chunk
            chunk_type = f.read(4)
            if chunk_type != b'MThd':
                raise ValueError("Not a valid MIDI file")
            
            chunk_length = struct.unpack('>I', f.read(4))[0]
            self.format_type = struct.unpack('>H', f.read(2))[0]
            self.num_tracks = struct.unpack('>H', f.read(2))[0]
            self.ticks_per_beat = struct.unpack('>H', f.read(2))[0]
            
            print(f"MIDI File: {self.filename}")
            print(f"Format Type: {self.format_type}")
            print(f"Number of Tracks: {self.num_tracks}")
            print(f"Ticks per Beat: {self.ticks_per_beat}\n")
            
            # Read track chunks
            for track_num in range(self.num_tracks):
                chunk_type = f.read(4)
                if chunk_type != b'MTrk':
                    raise ValueError(f"Expected track chunk, got {chunk_type}")
                
                chunk_length = struct.unpack('>I', f.read(4))[0]
                track_data = f.read(chunk_length)
                
                track = self.parse_track(track_data, track_num)
                self.tracks.append(track)
    
    def read_variable_length(self, data, offset):
        """Read a variable-length quantity from MIDI data"""
        value = 0
        while True:
            byte = data[offset]
            offset += 1
            value = (value << 7) | (byte & 0x7F)
            if not (byte & 0x80):
                break
        return value, offset
    
    def parse_track(self, data, track_num):
        """Parse a single track"""
        track = {
            'number': track_num,
            'name': f"Track {track_num}",
            'events': [],
            'notes': [],
            'program': None,
            'channel': None
        }
        
        offset = 0
        current_time = 0
        running_status = None
        active_notes = {}
        
        while offset < len(data):
            # Read delta time
            delta_time, offset = self.read_variable_length(data, offset)
            current_time += delta_time
            
            # Read event
            event_byte = data[offset]
            
            # Handle running status
            if event_byte & 0x80:  # Status byte
                status = event_byte
                offset += 1
                running_status = status
            else:  # Data byte, use running status
                status = running_status
            
            # Parse event based on status
            if status == 0xFF:  # Meta event
                meta_type = data[offset]
                offset += 1
                length, offset = self.read_variable_length(data, offset)
                meta_data = data[offset:offset + length]
                offset += length
                
                if meta_type == 0x03:  # Track name
                    try:
                        track['name'] = meta_data.decode('latin-1')
                    except:
                        track['name'] = f"Track {track_num}"
                
                track['events'].append({
                    'time': current_time,
                    'type': 'meta',
                    'meta_type': meta_type
                })
                
            elif status == 0xF0 or status == 0xF7:  # SysEx event
                length, offset = self.read_variable_length(data, offset)
                offset += length
                
            else:  # MIDI event
                event_type = status & 0xF0
                channel = status & 0x0F
                
                if event_type in [0x80, 0x90, 0xA0, 0xB0, 0xE0]:  # Two data bytes
                    data1 = data[offset]
                    data2 = data[offset + 1]
                    offset += 2
                    
                    if event_type == 0x90 and data2 > 0:  # Note On
                        track['channel'] = channel
                        active_notes[data1] = {
                            'start': current_time,
                            'velocity': data2
                        }
                        track['events'].append({
                            'time': current_time,
                            'type': 'note_on',
                            'note': data1,
                            'velocity': data2,
                            'channel': channel
                        })
                        
                    elif event_type == 0x80 or (event_type == 0x90 and data2 == 0):  # Note Off
                        if data1 in active_notes:
                            start_info = active_notes[data1]
                            duration = current_time - start_info['start']
                            track['notes'].append({
                                'note': data1,
                                'start': start_info['start'],
                                'duration': duration,
                                'velocity': start_info['velocity']
                            })
                            del active_notes[data1]
                        
                        track['events'].append({
                            'time': current_time,
                            'type': 'note_off',
                            'note': data1,
                            'channel': channel
                        })
                        
                elif event_type in [0xC0, 0xD0]:  # One data byte
                    data1 = data[offset]
                    offset += 1
                    
                    if event_type == 0xC0:  # Program change
                        track['program'] = data1
                        track['channel'] = channel
                        track['events'].append({
                            'time': current_time,
                            'type': 'program_change',
                            'program': data1,
                            'channel': channel
                        })
        
        return track
    
    def analyze_tracks(self):
        """Analyze all tracks and identify melody, bass, and drums"""
        print("="*60)
        print("TRACK ANALYSIS")
        print("="*60 + "\n")
        
        for track in self.tracks:
            notes = track['notes']
            
            print(f"Track {track['number']}: {track['name']}")
            print(f"  Channel: {track['channel']}")
            print(f"  Program: {track['program']} ({self.get_instrument_name(track['program'])})")
            print(f"  Note count: {len(notes)}")
            
            if notes:
                pitches = [n['note'] for n in notes]
                avg_pitch = sum(pitches) / len(pitches)
                pitch_range = max(pitches) - min(pitches)
                unique_notes = len(set(pitches))
                
                print(f"  Unique notes: {unique_notes}")
                print(f"  Average pitch: {avg_pitch:.1f} (MIDI note)")
                print(f"  Pitch range: {pitch_range} semitones")
                
                # Show first 20 notes
                print(f"  First 20 notes:")
                for idx, note in enumerate(notes[:20]):
                    note_name = self.midi_note_to_name(note['note'])
                    print(f"    {idx+1:2d}. {note_name:4s} (MIDI {note['note']:3d}) - "
                          f"Start: {note['start']:6d}, Duration: {note['duration']:4d}, "
                          f"Velocity: {note['velocity']:3d}")
            print()
        
        # Identify melody, bass, and drums
        print("="*60)
        print("TRACK IDENTIFICATION")
        print("="*60 + "\n")
        
        # Filter tracks with notes
        musical_tracks = [t for t in self.tracks if len(t['notes']) > 0]
        
        if not musical_tracks:
            print("No tracks with notes found!")
            return None
        
        # Score each track
        melody_track = None
        bass_track = None
        drums_track = None
        
        melody_max_score = 0
        bass_max_score = 0
        drums_max_score = 0
        
        for track in musical_tracks:
            notes = track['notes']
            pitches = [n['note'] for n in notes]
            avg_pitch = sum(pitches) / len(pitches)
            pitch_range = max(pitches) - min(pitches)
            
            # Melody scoring
            melody_score = 0
            melody_reasons = []
            
            if avg_pitch > 60:  # Middle C and above
                melody_score += 3
                melody_reasons.append("higher pitch")
            
            if pitch_range > 12:  # More than an octave
                melody_score += 4
                melody_reasons.append("good pitch variation")
            
            if len(notes) > 20:
                melody_score += 1
                melody_reasons.append("substantial notes")
            
            if avg_pitch > 72:  # High register
                melody_score += 2
                melody_reasons.append("high register")
            
            # Bass scoring
            bass_score = 0
            bass_reasons = []
            
            if avg_pitch < 50:  # Below D3
                bass_score += 4
                bass_reasons.append("low pitch")
            
            if pitch_range < 24:  # Limited range (less than 2 octaves)
                bass_score += 2
                bass_reasons.append("limited range")
            
            if len(notes) > 50:
                bass_score += 2
                bass_reasons.append("many notes (rhythmic)")
            
            # Check for bass instruments (programs 32-39)
            if track['program'] is not None and 32 <= track['program'] <= 39:
                bass_score += 5
                bass_reasons.append("bass instrument")
            
            # Drums scoring
            drums_score = 0
            drums_reasons = []
            
            if track['channel'] == 9:  # MIDI channel 10 (index 9) is drums
                drums_score += 10
                drums_reasons.append("drum channel (10)")
            
            if avg_pitch < 45:  # Very low notes
                drums_score += 2
                drums_reasons.append("very low pitch")
            
            if pitch_range < 5:  # Very limited pitch variation
                drums_score += 3
                drums_reasons.append("minimal pitch variation")
            
            if unique_notes < 5:  # Few unique notes
                drums_score += 2
                drums_reasons.append("few unique notes")
            
            # Check for percussion instruments (programs 112-127)
            if track['program'] is not None and track['program'] >= 112:
                drums_score += 4
                drums_reasons.append("percussion instrument")
            
            print(f"Track {track['number']}: {track['name']}")
            print(f"  Melody score: {melody_score} - {', '.join(melody_reasons) if melody_reasons else 'none'}")
            print(f"  Bass score: {bass_score} - {', '.join(bass_reasons) if bass_reasons else 'none'}")
            print(f"  Drums score: {drums_score} - {', '.join(drums_reasons) if drums_reasons else 'none'}")
            print(f"  Stats: {len(notes)} notes, Avg pitch: {avg_pitch:.1f}, Range: {pitch_range}\n")
            
            # Track best candidates
            if melody_score > melody_max_score:
                melody_max_score = melody_score
                melody_track = track
            
            if bass_score > bass_max_score:
                bass_max_score = bass_score
                bass_track = track
            
            if drums_score > drums_max_score:
                drums_max_score = drums_score
                drums_track = track
        
        # Display results
        print("*"*60)
        print("IDENTIFIED TRACKS")
        print("*"*60 + "\n")
        
        if melody_track:
            print(f"🎵 MELODY: Track {melody_track['number']} - {melody_track['name']}")
            print(f"   Score: {melody_max_score}")
            print(f"   Notes: {len(melody_track['notes'])}")
            pitches = [n['note'] for n in melody_track['notes']]
            print(f"   Avg pitch: {sum(pitches)/len(pitches):.1f}, Range: {max(pitches)-min(pitches)}")
            print()
        
        if bass_track:
            print(f"🎸 BASS: Track {bass_track['number']} - {bass_track['name']}")
            print(f"   Score: {bass_max_score}")
            print(f"   Notes: {len(bass_track['notes'])}")
            pitches = [n['note'] for n in bass_track['notes']]
            print(f"   Avg pitch: {sum(pitches)/len(pitches):.1f}, Range: {max(pitches)-min(pitches)}")
            print()
        
        if drums_track:
            print(f"🥁 DRUMS: Track {drums_track['number']} - {drums_track['name']}")
            print(f"   Score: {drums_max_score}")
            print(f"   Notes: {len(drums_track['notes'])}")
            pitches = [n['note'] for n in drums_track['notes']]
            print(f"   Avg pitch: {sum(pitches)/len(pitches):.1f}, Range: {max(pitches)-min(pitches)}")
            print()
        
        # Show melody sequence if found
        if melody_track:
            print("-"*60)
            print("MELODY SEQUENCE (first 50 notes):")
            print("-"*60)
            for idx, note in enumerate(melody_track['notes'][:50]):
                note_name = self.midi_note_to_name(note['note'])
                print(f"  {idx+1:3d}. {note_name:4s} (MIDI {note['note']:3d}) - "
                      f"Start: {note['start']:7d} ticks, Duration: {note['duration']:5d} ticks, "
                      f"Velocity: {note['velocity']:3d}")
            
            if len(melody_track['notes']) > 50:
                print(f"\n  ... and {len(melody_track['notes']) - 50} more notes")
        
        return {
            'melody': melody_track,
            'bass': bass_track,
            'drums': drums_track
        }
    
    def midi_note_to_name(self, note_number):
        """Convert MIDI note number to note name"""
        notes = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
        octave = (note_number // 12) - 1
        note = notes[note_number % 12]
        return f"{note}{octave}"
    
    def get_instrument_name(self, program):
        """Get instrument name from MIDI program number"""
        if program is None:
            return "Not specified"
        
        instruments = [
            "Acoustic Grand Piano", "Bright Acoustic Piano", "Electric Grand Piano", 
            "Honky-tonk Piano", "Electric Piano 1", "Electric Piano 2", "Harpsichord", "Clavinet",
            "Celesta", "Glockenspiel", "Music Box", "Vibraphone", "Marimba", "Xylophone", 
            "Tubular Bells", "Dulcimer",
            "Drawbar Organ", "Percussive Organ", "Rock Organ", "Church Organ", "Reed Organ", 
            "Accordion", "Harmonica", "Tango Accordion",
            "Acoustic Guitar (nylon)", "Acoustic Guitar (steel)", "Electric Guitar (jazz)", 
            "Electric Guitar (clean)", "Electric Guitar (muted)", "Overdriven Guitar", 
            "Distortion Guitar", "Guitar Harmonics",
            "Acoustic Bass", "Electric Bass (finger)", "Electric Bass (pick)", "Fretless Bass", 
            "Slap Bass 1", "Slap Bass 2", "Synth Bass 1", "Synth Bass 2",
            "Violin", "Viola", "Cello", "Contrabass", "Tremolo Strings", "Pizzicato Strings", 
            "Orchestral Harp", "Timpani",
            "String Ensemble 1", "String Ensemble 2", "Synth Strings 1", "Synth Strings 2", 
            "Choir Aahs", "Voice Oohs", "Synth Voice", "Orchestra Hit",
            "Trumpet", "Trombone", "Tuba", "Muted Trumpet", "French Horn", "Brass Section", 
            "Synth Brass 1", "Synth Brass 2",
            "Soprano Sax", "Alto Sax", "Tenor Sax", "Baritone Sax", "Oboe", "English Horn", 
            "Bassoon", "Clarinet",
            "Piccolo", "Flute", "Recorder", "Pan Flute", "Blown Bottle", "Shakuhachi", 
            "Whistle", "Ocarina",
            "Lead 1 (square)", "Lead 2 (sawtooth)", "Lead 3 (calliope)", "Lead 4 (chiff)", 
            "Lead 5 (charang)", "Lead 6 (voice)", "Lead 7 (fifths)", "Lead 8 (bass + lead)",
            "Pad 1 (new age)", "Pad 2 (warm)", "Pad 3 (polysynth)", "Pad 4 (choir)", 
            "Pad 5 (bowed)", "Pad 6 (metallic)", "Pad 7 (halo)", "Pad 8 (sweep)",
            "FX 1 (rain)", "FX 2 (soundtrack)", "FX 3 (crystal)", "FX 4 (atmosphere)", 
            "FX 5 (brightness)", "FX 6 (goblins)", "FX 7 (echoes)", "FX 8 (sci-fi)",
            "Sitar", "Banjo", "Shamisen", "Koto", "Kalimba", "Bag pipe", "Fiddle", "Shanai",
            "Tinkle Bell", "Agogo", "Steel Drums", "Woodblock", "Taiko Drum", "Melodic Tom", 
            "Synth Drum", "Reverse Cymbal",
            "Guitar Fret Noise", "Breath Noise", "Seashore", "Bird Tweet", "Telephone Ring", 
            "Helicopter", "Applause", "Gunshot"
        ]
        
        if 0 <= program < len(instruments):
            return instruments[program]
        return f"Unknown ({program})"

if __name__ == "__main__":
    import sys
    
    # Parse command line arguments
    if len(sys.argv) < 2:
        print("Usage: python3 parse_midi.py <midi_file>")
        print("\nExample:")
        print("  python3 parse_midi.py Yazoo.mid")
        print("  python3 parse_midi.py myfile.mid")
        print("\nThis will parse the MIDI file and identify melody, bass, and drums tracks.")
        sys.exit(1)
    
    filename = sys.argv[1]
    
    parser = MIDIParser(filename)
    try:
        parser.parse()
        parser.analyze_tracks()
    except FileNotFoundError:
        print(f"Error: File '{filename}' not found!")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
