import os
from datetime import timedelta

def vtt_to_lrc(vtt_content):
    lrc_lines = []
    entries = vtt_content.strip().split('\n\n')
    
    for entry in entries:
        lines = entry.split('\n')
        if len(lines) >= 3:
            timestamp_line = lines[1]
            text_lines = lines[2:]
            
            # Extract timestamps from the timestamp line
            start, _ = timestamp_line.strip().split(' --> ')
            start_time = parse_vtt_time(start)
            formatted_start = format_time(start_time)
            
            # Combine all text lines into one string
            text = ' '.join(text_lines).strip()
            
            # Add to LRC lines
            lrc_lines.append(f'[{formatted_start}] {text}')
    
    return '\n'.join(lrc_lines)

def parse_vtt_time(time_str):
    hours, minutes, seconds = time_str.split(':')
    seconds, milliseconds = seconds.split('.')
    return timedelta(hours=int(hours), minutes=int(minutes), seconds=int(seconds), milliseconds=int(milliseconds))

def format_time(td):
    total_seconds = td.total_seconds()
    minutes, seconds = divmod(total_seconds, 60)
    milliseconds = int((seconds - int(seconds)) * 100)
    seconds = int(seconds)
    return f'{int(minutes):02}:{seconds:02}.{milliseconds:02}'

def batch_convert(directory='.'):
    for filename in os.listdir(directory):
        if filename.endswith(('.vtt','.txt')):
            base_name = os.path.splitext(filename)[0].rsplit('.', 1)[0]
            vtt_file = os.path.join(directory, filename)
            lrc_file = os.path.join(directory, f'{base_name}.lrc')
            
            with open(vtt_file, 'r', encoding='utf-8') as file:
                vtt_content = file.read()
            
            lrc_content = vtt_to_lrc(vtt_content)
            
            with open(lrc_file, 'w', encoding='utf-8') as file:
                file.write(lrc_content)
            
            print(f"Converted {filename} to {lrc_file}")

if __name__ == '__main__':
    batch_convert()