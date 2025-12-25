#!/usr/bin/env python3
"""
Convert MIDI Track to Strudel.cc code
"""

import struct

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
                        
                elif event_type in [0xC0, 0xD0]:  # One data byte
                    data1 = data[offset]
                    offset += 1
                    
                    if event_type == 0xC0:  # Program change
                        track['program'] = data1
                        track['channel'] = channel
        
        return track
    
    def midi_note_to_name(self, note_number):
        """Convert MIDI note number to note name"""
        notes = ['c', 'cs', 'd', 'ds', 'e', 'f', 'fs', 'g', 'gs', 'a', 'as', 'b']
        octave = (note_number // 12) - 1
        note = notes[note_number % 12]
        return f"{note}{octave}"
    
    def convert_track_to_strudel(self, track_index):
        """Convert a track to Strudel code"""
        if track_index >= len(self.tracks):
            print(f"Track {track_index} not found!")
            return
        
        track = self.tracks[track_index]
        notes = track['notes']
        
        if not notes:
            print(f"Track {track_index} has no notes!")
            return
        
        print(f"Converting Track {track_index}: {track['name']}")
        print(f"Program: {track['program']}")
        print(f"Notes: {len(notes)}\n")
        
        # Group notes by time to find chords
        time_groups = {}
        for note in notes:
            start = note['start']
            if start not in time_groups:
                time_groups[start] = []
            time_groups[start].append(note)
        
        # Sort by time
        sorted_times = sorted(time_groups.keys())
        
        # Convert to Strudel notation
        strudel_notes = []
        prev_time = 0
        
        for time in sorted_times[:64]:  # Limit to first 64 events for readability
            notes_at_time = time_groups[time]
            
            # Convert notes to Strudel note names
            if len(notes_at_time) == 1:
                # Single note
                note_name = self.midi_note_to_name(notes_at_time[0]['note'])
                strudel_notes.append(note_name)
            else:
                # Chord - use array notation
                chord_notes = [self.midi_note_to_name(n['note']) for n in notes_at_time]
                strudel_notes.append(f"[{','.join(chord_notes)}]")
        
        # Create Strudel pattern
        print("="*60)
        print("STRUDEL.CC CODE")
        print("="*60 + "\n")
        
        # Basic pattern
        notes_str = ' '.join(strudel_notes)
        
        print("// Basic note sequence")
        print(f'note("{notes_str}")')
        print()
        
        print("// With sound (sawtooth synth)")
        print(f's("sawtooth").note("{notes_str}")')
        print()
        
        print("// With rhythm pattern (every 4th note)")
        print(f'note("{notes_str}").every(4, rev)')
        print()
        
        print("// With effects")
        print(f's("sawtooth")')
        print(f'  .note("{notes_str}")')
        print('  .lpf(2000)')
        print('  .room(0.5)')
        print()
        
        # More compact version
        print("// Compact version with pattern cycling")
        # Group into chunks of 8 for better readability
        chunks = [strudel_notes[i:i+8] for i in range(0, len(strudel_notes), 8)]
        
        print('stack(')
        for i, chunk in enumerate(chunks[:4]):  # First 4 chunks
            chunk_str = ' '.join(chunk)
            print(f'  note("{chunk_str}").s("sawtooth"),')
        print(')')
        print()
        
        # Create a more musical version
        print("// Musical version with timing")
        print('$: s("sawtooth")')
        print(f'  .note("{notes_str}")')
        print('  .lpf(sine.range(400, 2000))')
        print('  .decay(0.2)')
        print('  .sustain(0.1)')
        print('  .gain(0.6)')
        
        return strudel_notes

if __name__ == "__main__":
    import sys
    
    # Parse command line arguments
    if len(sys.argv) < 2:
        print("Usage: python3 convert_to_strudel.py <track_number> [midi_file]")
        print("\nExample:")
        print("  python3 convert_to_strudel.py 2              # Convert track 2 from Yazoo.mid")
        print("  python3 convert_to_strudel.py 4 myfile.mid   # Convert track 4 from myfile.mid")
        print("\nFirst, let's see what tracks are available:\n")
        
        # Show available tracks
        parser = MIDIParser("Yazoo.mid")
        parser.parse()
        
        print(f"MIDI File: Yazoo.mid")
        print(f"Available tracks: {len(parser.tracks)}\n")
        
        for track in parser.tracks:
            note_count = len(track['notes'])
            print(f"  Track {track['number']}: {track['name']}")
            print(f"    Notes: {note_count}, Program: {track['program']}, Channel: {track['channel']}")
        
        print("\nNow specify a track number to convert!")
        sys.exit(1)
    
    track_num = int(sys.argv[1])
    midi_file = sys.argv[2] if len(sys.argv) > 2 else "Yazoo.mid"
    
    # Parse and convert
    parser = MIDIParser(midi_file)
    parser.parse()
    
    if track_num < 0 or track_num >= len(parser.tracks):
        print(f"Error: Track {track_num} not found!")
        print(f"Available tracks: 0-{len(parser.tracks)-1}")
        sys.exit(1)
    
    parser.convert_track_to_strudel(track_num)

