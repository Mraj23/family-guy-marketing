
## 📦 Setup Requirements:

### 1. Install Dependencies:
```bash
pip install fish-audio-sdk streamlit moviepy pillow numpy python-dotenv
```

### 2. Create Environment File using the `.env.example` template:
```
FISH_AUDIO_API_KEY=your_api_key_here
```

### 3. Add Required Files:
- Place `peter.png` in the same folder as this script
- Place `stewie.png` in the same folder as this script  
- Place `background.mp4` in the same folder as this script
- PNG files with transparent backgrounds work best for characters
- MP4 video should be engaging content (Minecraft gameplay, etc.)

## 📝 How to Use:

### 1. **Get Fish Audio API Key**
- Sign up at [Fish Audio](https://fish.audio/) 
- Get your API key from [API Dashboard](https://fish.audio/go-api/)
- Add it to your .env file

### 2. **Configure Voice Models**
- Peter's ID is pre-configured, add Stewie's ID you can replace it with another ID from fish audio

### 3. **Add Your Content**
- Place your background video as `background.mp4`
- Ensure character images are ready and named peter.png and stewie.png

### 4. **Write Your Conversation**
- Use the simple format: `Peter: [dialogue]` or `Stewie: [dialogue]`
- Each line should start with the speaker's name followed by a colon

### 5. **Generate & Download**
- Click generate and wait (2-5 minutes typically)
- To include subtitles directly in your video, leave the "Show Subtitles on Video" option checked at the top of the app.
- **If you want to generate captions using CapCut or another tool, make sure to toggle OFF the "Show Subtitles on Video" option at the top of the app before generating your video.**
- Preview and download your video

### 📝 Conversation Format Example:
```
Peter: Why are databases so confusing?
Stewie: [sighs] Peter, databases are just organized filing cabinets for data.
Peter: But what's SQL?
Stewie: SQL is the language you use to ask the database questions.
Peter: Like... "Hey database, show me all customers from New York"?
Stewie: Exactly! You're getting it, Peter.
