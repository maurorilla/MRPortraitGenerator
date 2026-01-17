import requests
from app import app
from database import db, OptionItem

# Data to populate
data = {
    "gender": [
        ("Woman", "woman"), ("Man", "man"), ("Non-binary", "non-binary"),
        ("Female Cyborg", "female cyborg"), ("Male Cyborg", "male cyborg"),
        ("Goddess", "goddess"), ("God", "god"), ("Warrior", "warrior")
    ],
    "age": [
        ("Child", "child"), ("Teenager", "teenager"), ("Young Adult", "young adult"),
        ("Adult", "adult"), ("Middle-aged", "middle-aged"), ("Elderly", "elderly"),
        ("Ancient", "ancient")
    ],
    "ethnicity": [
        ("Caucasian", "caucasian"), ("African", "african"), ("Asian", "asian"),
        ("Hispanic", "hispanic"), ("Middle Eastern", "middle eastern"), ("Indian", "indian"),
        ("Native American", "native american"), ("Pacific Islander", "pacific islander"),
        ("Mixed", "mixed race"), ("Fantasy", "fantasy skin")
    ],
    "hair_color": [
        ("Blonde", "blonde"), ("Brunette", "brunette"), ("Black", "black"),
        ("Red", "red"), ("White", "white"), ("Grey", "grey"), ("Silver", "silver"),
        ("Platinum", "platinum"), ("Pink", "pink"), ("Blue", "blue"),
        ("Purple", "purple"), ("Green", "green"), ("Rainbow", "rainbow"),
        ("Ombre", "ombre")
    ],
    "eye_color": [
        ("Blue", "blue"), ("Green", "green"), ("Brown", "brown"), ("Hazel", "hazel"),
        ("Amber", "amber"), ("Grey", "grey"), ("Violet", "violet"),
        ("Red", "red"), ("Golden", "golden"), ("Heterochromia", "heterochromia")
    ],
    "skin_color": [
        ("Pale", "pale"), ("Fair", "fair"), ("Olive", "olive"), ("Tan", "tan"),
        ("Dark", "dark"), ("Deep", "deep ebony"), ("Porcelain", "porcelain"),
        ("Bronze", "bronze"), ("Blue-ish", "blue-tinted"), ("Green-ish", "green-tinted")
    ],
    "style": [
        ("Photorealistic", "photorealistic, 8k, highly detailed"),
        ("Cinematic", "cinematic lighting, movie scene, depth of field"),
        ("Anime", "anime style, vibrant colors"),
        ("Oil Painting", "oil painting, textured brushstrokes, classical art"),
        ("Cyberpunk", "cyberpunk, neon lights, futuristic"),
        ("Watercolor", "watercolor painting, soft edges, artistic"),
        ("Digital Art", "digital art, trending on artstation"),
        ("Concept Art", "concept art, detailed character design"),
        ("Fantasy", "fantasy art, magical atmosphere"),
        ("Sci-Fi", "sci-fi, futuristic, high tech"),
        ("Pencil Sketch", "pencil sketch, graphite, monochrome"),
        ("3D Render", "3D render, unreal engine 5, ray tracing"),
        ("Pop Art", "pop art, comic book style, bold lines")
    ],
    "lighting": [
        ("Studio", "studio lighting, softbox"),
        ("Natural", "natural lighting, sunlight"),
        ("Dramatic", "dramatic lighting, high contrast, chiaroscuro"),
        ("Neon", "neon lighting, colorful lights"),
        ("Golden Hour", "golden hour, warm light, sunset"),
        ("Cinematic", "cinematic lighting, atmospheric"),
        ("Rembrandt", "rembrandt lighting"),
        ("Volumetric", "volumetric lighting, god rays"),
        ("Low Key", "low key lighting, dark shadows"),
        ("High Key", "high key lighting, bright")
    ]
}


def populate():
    with app.app_context():
        # Force recreation of tables to add new column
        db.drop_all()
        db.create_all()
        print("Tables recreated.")
        
        preferred_defaults = {
            'gender': 'Woman',
            'age': 'Adult',
            'ethnicity': 'Caucasian',
            'style': 'Photorealistic',
            'lighting': 'Studio'
        }

        for category, items in data.items():
            print(f"Processing category: {category}")
            preferred_label = preferred_defaults.get(category)
            for index, (label, value) in enumerate(items):
                # Determine default: 
                # For simplicity, let's make the first item default OR specific ones
                is_default = False

                if preferred_label:
                    if label == preferred_label:
                        is_default = True
                elif index == 0:
                    is_default = True
                
                # ... others default to False unless specified
                
                new_item = OptionItem(
                    category=category, 
                    label=label, 
                    value=value,
                    is_default=is_default
                )
                db.session.add(new_item)
                print(f"  Added: {label} (Default: {is_default})")
        
        db.session.commit()
        print("Done!")

if __name__ == "__main__":
    populate()
