import streamlit as st
import os
import tempfile
from moviepy import *
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import time
from typing import List, Dict, Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Fish Audio SDK
try:
    from fish_audio_sdk import Session, TTSRequest, ReferenceAudio
    FISH_SDK_AVAILABLE = True
except ImportError:
    FISH_SDK_AVAILABLE = False
    st.error("❌ Fish Audio SDK not installed. Run: pip install fish-audio-sdk")
    st.stop()

# Page config
st.set_page_config(
    page_title="Brainrot Video Generator", 
    page_icon="🧠", 
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        text-align: center;
        color: #ff6b35;
        font-size: 2.5rem;
        font-weight: bold;
        margin-bottom: 2rem;
    }
    .character-input {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
    .peter-section {
        border-left: 5px solid #ff4444;
    }
    .stewie-section {
        border-left: 5px solid #4444ff;
    }
    .stButton > button {
        width: 100%;
        height: 50px;
        font-size: 18px;
        font-weight: bold;
    }
    .fish-audio-info {
        background-color: #e8f4fd;
        border: 1px solid #bee5eb;
        border-radius: 5px;
        padding: 10px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

class FishAudioTTS:
    """Fish Audio TTS API handler using official SDK"""
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.session = Session(api_key)
    
    def test_api_key(self) -> bool:
        """Test if the Fish Audio API key is valid"""
        try:
            # Test with a simple TTS request
            test_request = TTSRequest(text="test")
            # Try to make a request (this will validate the API key)
            for chunk in self.session.tts(test_request):
                # Just test the first chunk
                break
            return True
        except Exception as e:
            st.error(f"API test failed: {str(e)}")
            return False
    
    def generate_speech(self, text: str, reference_id: Optional[str] = None, 
                       backend: str = "s1") -> Optional[bytes]:
        """Generate speech using Fish Audio SDK"""
        
        try:
            # Create TTS request
            if reference_id:
                # Use reference ID (uploaded model)
                request = TTSRequest(
                    text=text,
                    reference_id=reference_id,
                    chunk_length=200,
                    format="mp3",
                    mp3_bitrate=128,
                    normalize=True,
                    latency="normal"
                )
            else:
                # Use default voice
                request = TTSRequest(
                    text=text,
                    chunk_length=200,
                    format="mp3", 
                    mp3_bitrate=128,
                    normalize=True,
                    latency="normal"
                )
            
            # Generate speech and collect chunks
            audio_data = b""
            for chunk in self.session.tts(request, backend=backend):
                audio_data += chunk
            
            return audio_data if audio_data else None
                
        except Exception as e:
            st.error(f"Error generating speech: {str(e)}")
            return None

def check_required_files():
    """Check if required files exist"""
    required_files = {
        'peter.png': 'Peter Griffin image',
        'stewie.png': 'Stewie Griffin image',
        'background.mp4': 'Background video (Minecraft gameplay, etc.)'
    }
    
    missing_files = []
    for filename, description in required_files.items():
        if not os.path.exists(filename):
            missing_files.append(f"❌ {filename} ({description})")
    
    if missing_files:
        st.error("Missing required files:")
        for file in missing_files:
            st.error(file)
        st.info("💡 Place peter.png, stewie.png, and background.mp4 in the same folder as this script")
        return False
    
    return True

def setup_fish_audio():
    """Setup Fish Audio API and model IDs from environment variables"""
    api_key = os.getenv('FISH_AUDIO_API_KEY')
    peter_model_id = os.getenv('PETER_MODEL_ID')
    stewie_model_id = os.getenv('STEWIE_MODEL_ID')
    
    missing_vars = []
    if not api_key:
        missing_vars.append("FISH_AUDIO_API_KEY")
    if not peter_model_id:
        missing_vars.append("PETER_MODEL_ID")
    if not stewie_model_id:
        missing_vars.append("STEWIE_MODEL_ID")
    
    if missing_vars:
        st.error(f"❌ Missing environment variables: {', '.join(missing_vars)}")
        st.markdown("""
        <div class="fish-audio-info">
        <h4>🐟 Fish Audio Setup Required</h4>
        <p><strong>Create a .env file with:</strong></p>
        <code>
        FISH_AUDIO_API_KEY=your_api_key_here<br/>
        PETER_MODEL_ID=your_peter_model_id<br/>
        STEWIE_MODEL_ID=your_stewie_model_id
        </code>
        <p><strong>Get your API key from:</strong> <a href="https://fish.audio/go-api/" target="_blank">https://fish.audio/go-api/</a></p>
        <p><strong>Get model IDs from:</strong> Your Fish Audio dashboard after creating voice models</p>
        </div>
        """, unsafe_allow_html=True)
        return None, None, None
    
    return api_key, peter_model_id, stewie_model_id

def create_subtitle_clip(text, duration, fontsize=80, color='white', stroke_color='black', stroke_width=4):
    """Create a subtitle text clip with no background, just text overlay with smart line breaks"""
    def make_frame(t):
        # Create transparent image for subtitle area (mobile dimensions)
        img_width, img_height = 1080, 400  # Taller area for multi-line text
        img = Image.new('RGBA', (img_width, img_height), (0, 0, 0, 0))  # Fully transparent
        draw = ImageDraw.Draw(img)
        
        # Try different font paths for cross-platform compatibility
        font_paths = [
            "arial.ttf",  # Windows
            "/System/Library/Fonts/Arial.ttf",  # macOS
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"  # Linux alt
        ]
        
        font = None
        for font_path in font_paths:
            try:
                font = ImageFont.truetype(font_path, fontsize)
                break
            except:
                continue
        
        if font is None:
            font = ImageFont.load_default()
        
        # Character-count based text wrapping with word boundary respect
        words = text.split()
        lines = []
        current_line = ""
        max_chars_per_line = 25
        
        for word in words:
            # Check if adding this word would exceed character limit
            test_line = current_line + (" " if current_line else "") + word
            
            if len(test_line) <= max_chars_per_line:
                current_line = test_line
            else:
                # Current line is full, start a new line
                if current_line:
                    lines.append(current_line)
                current_line = word
                
                # If single word is longer than max_chars, we'll have to use it anyway
                # but it will be on its own line
        
        # Add the last line if it has content
        if current_line:
            lines.append(current_line)
        
        # Limit to maximum 3 lines for mobile readability
        if len(lines) > 3:
            # If more than 3 lines, try to redistribute more evenly
            all_text = text
            third_length = len(all_text) // 3
            
            lines = []
            words = all_text.split()
            current_line = ""
            target_length = third_length
            
            for word in words:
                test_line = current_line + (" " if current_line else "") + word
                
                if len(test_line) <= target_length or len(lines) >= 2:
                    current_line = test_line
                else:
                    if current_line:
                        lines.append(current_line)
                        current_line = word
                        # Adjust target for remaining lines
                        remaining_text = " ".join(words[words.index(word):])
                        remaining_lines = 3 - len(lines)
                        if remaining_lines > 0:
                            target_length = len(remaining_text) // remaining_lines
            
            if current_line:
                lines.append(current_line)
        
        # Calculate positioning for centered multi-line text
        line_height = fontsize + 15  # More spacing for mobile
        total_height = len(lines) * line_height
        start_y = (img_height - total_height) // 2
        
        # Draw each line with proper centering (no width calculation needed now)
        for i, line in enumerate(lines):
            # Simple centering since we're using character limits
            bbox = draw.textbbox((0, 0), line, font=font)
            text_width = bbox[2] - bbox[0]
            
            # Center horizontally with safe margins
            x = (img_width - text_width) // 2
            
            # Ensure minimum margins (safety check)
            min_margin = 40
            if x < min_margin:
                x = min_margin
            elif x + text_width > img_width - min_margin:
                x = img_width - text_width - min_margin
            
            y = start_y + (i * line_height)
            
            # Draw stroke (outline)
            for adj_x in range(-stroke_width, stroke_width + 1):
                for adj_y in range(-stroke_width, stroke_width + 1):
                    if adj_x != 0 or adj_y != 0:
                        draw.text((x + adj_x, y + adj_y), line, font=font, fill=stroke_color)
            
            # Draw main text
            draw.text((x, y), line, font=font, fill=color)
        
        # Convert to numpy array (keep alpha channel for transparency)
        return np.array(img)
    
    return VideoClip(make_frame, duration=duration)

def parse_conversation(conversation_text):
    """Parse conversation text in the format 'Speaker: text' into dialogue list"""
    dialogue = []
    lines = conversation_text.strip().split('\n')
    
    for line in lines:
        line = line.strip()
        if not line:  # Skip empty lines
            continue
            
        # Check if line starts with "Peter:" or "Stewie:" (case insensitive)
        if line.lower().startswith('peter:'):
            text = line[6:].strip()  # Remove "Peter:" and whitespace
            if text:  # Only add if there's actual text
                dialogue.append(('peter', text))
        elif line.lower().startswith('stewie:'):
            text = line[7:].strip()  # Remove "Stewie:" and whitespace
            if text:  # Only add if there's actual text
                dialogue.append(('stewie', text))
    
    return dialogue

def create_brainrot_video(dialogue, peter_model_id, stewie_model_id, fish_tts: FishAudioTTS, render_subtitles: bool):
    """Create the final brainrot video"""
    
    temp_dir = tempfile.mkdtemp()
    audio_clips = []
    subtitle_clips = []
    character_clips = []
    
    current_time = 0
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    try:
        # Load background video from local file
        status_text.text("🎬 Loading background video...")
        background = VideoFileClip("background.mp4")
        
        # Convert background to vertical mobile format (9:16 aspect ratio)
        status_text.text("📱 Converting to mobile format...")
        # Resize to fit height, then crop to mobile width
        background = background.resized(height=1920)
        
        # Crop to center if wider than mobile width
        if background.w > 1080:
            background = background.cropped(x_center=background.w/2, width=1080)
        # If narrower, resize to fit width
        elif background.w < 1080:
            background = background.resized(width=1080)
        
        # Load and resize character images for mobile (bigger for vertical screen)
        status_text.text("🖼️ Processing character images for mobile...")
        peter_img = ImageClip("peter.png").with_duration(1).resized(height=800)
        stewie_img = ImageClip("stewie.png").with_duration(1).resized(height=600)
        
        total_steps = len(dialogue)
        
        for i, (character, text) in enumerate(dialogue):
            status_text.text(f"🎤 Generating speech for {character.title()}: {text[:30]}...")
            progress_bar.progress((i + 1) / (total_steps * 2))  # First half for audio generation
            
            # Choose model and image
            model_id = peter_model_id if character == 'peter' else stewie_model_id
            char_img = peter_img if character == 'peter' else stewie_img
            
            # Generate speech using hardcoded s1 backend
            audio_data = fish_tts.generate_speech(text, reference_id=model_id, backend="s1")
            if not audio_data:
                st.error(f"❌ Failed to generate speech for: {text}")
                continue
            
            # Save audio to temp file
            audio_path = os.path.join(temp_dir, f"audio_{i}.mp3")
            with open(audio_path, 'wb') as f:
                f.write(audio_data)
            
            # Create audio clip
            try:
                audio_clip = AudioFileClip(audio_path)
                audio_duration = audio_clip.duration
                
                # Set start time for audio
                audio_clip = audio_clip.with_start(current_time)
                audio_clips.append(audio_clip)
                
                # Create subtitle clip positioned for mobile readability (slightly lower than top)
                if render_subtitles:
                    subtitle = create_subtitle_clip(text, audio_duration).with_start(current_time).with_position(('center', 600))
                    subtitle_clips.append(subtitle)
                
                # Create character image clip positioned at bottom of mobile screen
                char_clip = char_img.with_start(current_time).with_duration(audio_duration)
                y_pos = 900 if character == 'peter' else 1200
                char_clip = char_clip.with_position(('center', y_pos))
                character_clips.append(char_clip)
                
                current_time += audio_duration + 0.3  # Small pause between lines
                
            except Exception as e:
                st.error(f"❌ Error processing audio clip {i}: {str(e)}")
                continue
        
        if not audio_clips:
            st.error("❌ No audio clips were generated successfully!")
            return None
        
        # Calculate total duration
        total_duration = current_time - 0.3  # Remove last pause
        
        status_text.text("🎥 Processing background video...")
        progress_bar.progress(0.6)
        
        # Prepare background video (loop if necessary)
        if background.duration < total_duration:
            # Loop the background video
            n_loops = int(np.ceil(total_duration / background.duration))
            background = concatenate_videoclips([background] * n_loops)
        
        background = background.subclipped(0, total_duration)
        
        status_text.text("🎬 Compositing final video...")
        progress_bar.progress(0.8)
        
        # Combine all elements with proper layering
        # Background -> Characters -> Subtitles (on top)
        if render_subtitles:
            final_video = CompositeVideoClip([
                background,
                *character_clips,
                *subtitle_clips
            ])
        else:
            final_video = CompositeVideoClip([
                background,
                *character_clips
            ])
        
        # Add audio
        if audio_clips:
            final_audio = CompositeAudioClip(audio_clips)
            final_video = final_video.with_audio(final_audio)
        
        # Export video
        output_path = os.path.join(temp_dir, "brainrot_video.mp4")
        status_text.text("📤 Exporting video... This may take a few minutes...")
        progress_bar.progress(0.9)
        
        final_video.write_videofile(
            output_path,
            fps=30,  # Higher FPS for mobile
            codec='libx264',
            audio_codec='aac',
            temp_audiofile=os.path.join(temp_dir, 'temp-audio.m4a'),
            remove_temp=True,
            logger=None,
            preset='medium',  # Good quality/speed balance for mobile
            ffmpeg_params=['-crf', '23']  # Good compression for mobile uploads
        )
        
        progress_bar.progress(1.0)
        status_text.text("✅ Video generated successfully!")
        
        # Clean up
        final_video.close()
        background.close()
        for clip in audio_clips:
            clip.close()
        
        return output_path
        
    except Exception as e:
        st.error(f"❌ Error creating video: {str(e)}")
        import traceback
        st.error(f"Full error: {traceback.format_exc()}")
        return None

def main():
    st.markdown('<h1 class="main-header">🧠 Brainrot Video Generator</h1>', unsafe_allow_html=True)
    st.markdown("### Create viral educational content with Peter and Stewie Griffin!")    
    # Check required files
    if not check_required_files():
        return
    
    # Setup Fish Audio API and get model IDs
    setup_result = setup_fish_audio()
    if not setup_result[0]:  # If api_key is None
        return
    
    api_key, peter_model_id, stewie_model_id = setup_result
    
    # Initialize Fish Audio TTS
    fish_tts = FishAudioTTS(api_key)
    
    # Test API key
    if not fish_tts.test_api_key():
        st.error("❌ Invalid Fish Audio API key! Please check your .env file.")
        return
    
    st.success("✅ Fish Audio API key is valid!")
    
    # Subtitle rendering toggle (moved to top)
    render_subtitles = st.checkbox("Show Subtitles on Video", value=True)
    
    # Sidebar for configuration
    st.sidebar.header("🎛️ Configuration")
    
    # Show current model IDs
    st.sidebar.subheader("🎤 Voice Models (from .env)")
    st.sidebar.info(f"Peter: {peter_model_id}")
    st.sidebar.info(f"Stewie: {stewie_model_id}")
    st.sidebar.caption("💡 Edit your .env file to change model IDs")
    
    # Show current backend
    st.sidebar.subheader("🤖 TTS Backend")
    st.sidebar.info("Using: s1 (OpenAudio)")
    st.sidebar.caption("💡 Hardcoded to use the latest model")
    
    # Show required files status
    st.sidebar.subheader("📁 Required Files")
    files_to_check = ['peter.png', 'stewie.png', 'background.mp4']
    for file in files_to_check:
        if os.path.exists(file):
            st.sidebar.success(f"✅ {file}")
        else:
            st.sidebar.error(f"❌ {file}")
    
    st.sidebar.caption("💡 All files should be in the same folder as this script")
    
    # Main content area - Conversation Input
    st.subheader("🗣️ Write Your Conversation")
    st.markdown("**Format:** Start each line with `Peter:` or `Stewie:` followed by their dialogue")
    
    conversation_text = st.text_area(
        "Enter your conversation:",
        height=400,
        help="Each line should start with 'Peter:' or 'Stewie:' followed by their dialogue. You can include stage directions in brackets like [chuckles].",
        placeholder="Peter: Why do VPCs cost so much money?\nStewie: Oh Peter, VPCs are Virtual Private Clouds..."
    )
    
    # Parse and preview conversation
    if conversation_text.strip():
        dialogue = parse_conversation(conversation_text)
        
        if dialogue:
            st.subheader("📋 Conversation Preview")
            st.write(f"**Total lines:** {len(dialogue)}")
            
            for i, (speaker, text) in enumerate(dialogue):
                if speaker == 'peter':
                    st.markdown(f"**{i+1}.** 🔴 **Peter:** {text}")
                else:
                    st.markdown(f"**{i+1}.** 🔵 **Stewie:** {text}")
        else:
            st.warning("No valid dialogue found. Make sure each line starts with 'Peter:' or 'Stewie:'")
    else:
        st.info("Enter your conversation above to see a preview")
    
    # Generate button
    st.markdown("---")
    
    generate_col1, generate_col2, generate_col3 = st.columns([1, 2, 1])
    
    with generate_col2:
        if st.button("🎬 Generate Brainrot Video", type="primary"):
            # Parse conversation text
            dialogue = parse_conversation(conversation_text)
            
            # Validation
            if not dialogue:
                st.error("❌ No valid dialogue found! Make sure each line starts with 'Peter:' or 'Stewie:'")
                return
            
            # Generate video using local files
            with st.spinner("🎬 Generating your brainrot masterpiece with Fish Audio..."):
                output_path = create_brainrot_video(
                    dialogue, peter_model_id, stewie_model_id, fish_tts, render_subtitles
                )
            
            if output_path and os.path.exists(output_path):
                st.success("🎉 Video generated successfully!")
                
                # Read and display video
                with open(output_path, 'rb') as video_file:
                    video_bytes = video_file.read()
                    st.video(video_bytes)
                
                # Download button
                st.download_button(
                    label="📥 Download Video",
                    data=video_bytes,
                    file_name=f"brainrot_video_{int(time.time())}.mp4",
                    mime="video/mp4",
                    use_container_width=True
                )
            else:
                st.error("❌ Failed to generate video. Please check the error messages above.")
    

if __name__ == "__main__":
    main()
