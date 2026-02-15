from datetime import datetime, timezone
from typing import Optional
from secrets import token_urlsafe
from werkzeug.security import generate_password_hash, check_password_hash
import sqlalchemy as sa
import sqlalchemy.orm as so
import uuid, jwt
from time import time
from flask_login import UserMixin
from flask import current_app
from hashlib import md5

from app import db, login

@login.user_loader
def load_user(id):
    return db.session.get(User, int(id))

followers = sa.Table(
    'followers',
    db.metadata,
    sa.Column('follower_id', sa.Integer, sa.ForeignKey('user.id', name='fk_follower_user'), primary_key=True),
    sa.Column('followed_id', sa.Integer, sa.ForeignKey('user.id', name='fk_followed_user'), primary_key=True)
)

class User(UserMixin, db.Model):
    id: so.Mapped[int] = so.mapped_column(primary_key=True)
    username: so.Mapped[str] = so.mapped_column(sa.String(64), index=True, unique=True)
    email: so.Mapped[str] = so.mapped_column(sa.String(120), index=True, unique=True)
    display_name: so.Mapped[Optional[str]] = so.mapped_column(sa.String(120), index=True, unique=True)
    password_hash: so.Mapped[Optional[str]] = so.mapped_column(sa.String(256))
    upload_key: so.Mapped[str] = so.mapped_column(sa.String(36), unique=True, default=lambda: str(uuid.uuid4()))
    about_me: so.Mapped[Optional[str]] = so.mapped_column(sa.String(140))
    last_seen: so.Mapped[Optional[datetime]] = so.mapped_column(default=lambda: datetime.now(timezone.utc))

    clips: so.WriteOnlyMapped['Clip'] = so.relationship(back_populates='author')
    following: so.WriteOnlyMapped['User'] = so.relationship(
        secondary=followers, primaryjoin=(followers.c.follower_id == id),
        secondaryjoin=(followers.c.followed_id == id),
        back_populates='followers')
    followers: so.WriteOnlyMapped['User'] = so.relationship(
        secondary=followers, primaryjoin=(followers.c.followed_id == id),
        secondaryjoin=(followers.c.follower_id == id),
        back_populates='following')

    def __repr__(self):
        return f'<User {self.username}>'

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def avatar(self, size):
        digest = md5(self.email.lower().encode('utf-8')).hexdigest()
        return f'https://www.gravatar.com/avatar/{digest}?d=identicon&s={size}'
    
    def follow(self, user):
        if not self.is_following(user):
            self.following.add(user)

    def unfollow(self, user):
        if self.is_following(user):
            self.following.remove(user)

    def is_following(self, user):
        query = self.following.select().where(User.id == user.id)
        return db.session.scalar(query) is not None

    def followers_count(self):
        query = sa.select(sa.func.count()).select_from(self.followers.select().subquery())
        return db.session.scalar(query)

    def following_count(self):
        query = sa.select(sa.func.count()).select_from(self.following.select().subquery())
        return db.session.scalar(query)
    
    def following_clips(self, include_own=True):
        Author = so.aliased(User)
        Follower = so.aliased(User)
        where_clause = [(Follower.id == self.id)]
        if include_own:
            where_clause.append((Author.id == self.id))
        return (
            sa.select(Clip)
            .join(Clip.author.of_type(Author))
            .join(Author.followers.of_type(Follower), isouter=True)
            .where(sa.or_(*where_clause))
            .group_by(Clip)
            .order_by(Clip.created_at.desc())
        )

    def get_reset_password_token(self, expires_in=600):
        return jwt.encode({'reset_password': self.id, 'exp': time() + expires_in}, current_app.config['SECRET_KEY'], algorithm='HS256')
    
    @staticmethod
    def verify_reset_password_token(token):
        try:
            id = jwt.decode(token, current_app.config['SECRET_KEY'], algorithms=['HS256'])['reset_password']
        except:
            return
        return db.session.get(User, id)

class Clip(db.Model):
    __searchable__ = ['title','description']
    id: so.Mapped[int] = so.mapped_column(primary_key=True)
    user_id: so.Mapped[int] = so.mapped_column(sa.ForeignKey(User.id, name='fk_clip_user'), index=True)
    slug: so.Mapped[str] = so.mapped_column(sa.String(14), index=True, unique=True, default=lambda: token_urlsafe(10))
    title: so.Mapped[str] = so.mapped_column(sa.String(140))
    description: so.Mapped[str] = so.mapped_column(sa.Text)
    created_at: so.Mapped[datetime] = so.mapped_column(default=lambda: datetime.now(timezone.utc))
    last_viewed_at: so.Mapped[Optional[datetime]] = so.mapped_column()
    language: so.Mapped[Optional[str]] = so.mapped_column(sa.String(5))
    
    author: so.Mapped[User] = so.relationship(back_populates='clips')
    clipfiles: so.Mapped['ClipFile'] = so.relationship(back_populates='clip')

    def __repr__(self):
        return f'<Clip {self.title}>'
    
class ClipFile(db.Model):
    id: so.Mapped[int] = so.mapped_column(primary_key=True)
    clip_id: so.Mapped[int] = so.mapped_column(sa.ForeignKey(Clip.id, name='fk_clipfile_clip'), index=True)
    version: so.Mapped[int] = so.mapped_column(index=True)
    filename: so.Mapped[str] = so.mapped_column(sa.String(64), unique=True)
    created_at: so.Mapped[datetime] = so.mapped_column(default=lambda: datetime.now(timezone.utc))

    clip: so.Mapped[Clip] = so.relationship(back_populates='clipfiles')

    def __repr__(self):
        return f'<ClipFile {self.clip.title} version {str(self.version)}>'

class ConfigValue(db.Model):
    key: so.Mapped[str] = so.mapped_column(sa.String(128), primary_key=True)
    value: so.Mapped[str] = so.mapped_column(sa.Text)
    description: so.Mapped[str] = so.mapped_column(sa.String(256))

    def __repr__(self):
        return f'<ConfigValue {self.key}: {self.value}>'

    @staticmethod
    def get(key, default=None):
        if key in current_app.config:
            return current_app.config[key]
        db_config_item = db.session.execute(sa.select(ConfigValue).where(ConfigValue.key == key)).all()
        if len(db_config_item) == 1:
            return db_config_item[0][key]
        return default