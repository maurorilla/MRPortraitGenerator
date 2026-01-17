from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class PortraitSettings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False) # Name for the saved preset
    gender = db.Column(db.String(50))
    age = db.Column(db.String(50))
    ethnicity = db.Column(db.String(50))
    hair_color = db.Column(db.String(50))
    eye_color = db.Column(db.String(50))
    skin_color = db.Column(db.String(50))
    style = db.Column(db.String(50))
    lighting = db.Column(db.String(50))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'gender': self.gender,
            'age': self.age,
            'ethnicity': self.ethnicity,
            'hair_color': self.hair_color,
            'eye_color': self.eye_color,
            'skin_color': self.skin_color,
            'style': self.style,
            'lighting': self.lighting
        }

class GeneratedImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    prompt = db.Column(db.Text, nullable=False)
    seed = db.Column(db.Integer, nullable=False)
    settings_id = db.Column(db.Integer, db.ForeignKey('portrait_settings.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'prompt': self.prompt,
            'seed': self.seed,
            'created_at': self.created_at.isoformat()
        }

class OptionItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(50), nullable=False, index=True) # e.g., 'gender', 'age'
    label = db.Column(db.String(100), nullable=False) # Display text
    value = db.Column(db.String(100), nullable=False) # Value for prompt
    is_default = db.Column(db.Boolean, default=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'category': self.category,
            'label': self.label,
            'value': self.value,
            'is_default': self.is_default
        }
