from datetime import datetime, timezone
from flask import render_template, flash, redirect, url_for, request, g, current_app
from flask_login import current_user, login_required
from flask_babel import _, get_locale
import sqlalchemy as sa
from langdetect import detect, LangDetectException
from app import db
from app.main.forms import EditProfileForm, EmptyForm, ClipForm
from app.models import User, Clip
from app.translate import translate
from app.main import bp
from app.main.forms import SearchForm


@bp.before_app_request
def before_request():
    if current_user.is_authenticated:
        current_user.last_seen = datetime.now(timezone.utc)
        db.session.commit()
        g.search_form = SearchForm()
    g.locale = str(get_locale())


@bp.route('/', methods=['GET', 'POST'])
@bp.route('/index', methods=['GET', 'POST'])
@login_required
def index():
    form = ClipForm()
    if form.validate_on_submit():
        try:
            language = detect(form.description.data)
        except LangDetectException:
            language = ''
        clip = Clip(title=form.title.data, description=form.description.data, author=current_user, language=language)
        db.session.add(clip)
        db.session.commit()
        flash(_('Your clip is now live!'))
        return redirect(url_for('main.index'))
    page = request.args.get('page', 1, type=int)
    clips = db.paginate(current_user.following_clips(), page=page, per_page=current_app.config['CLIPS_PER_PAGE'], error_out=False)
    next_url = url_for('main.index', page=clips.next_num) if clips.has_next else None
    prev_url = url_for('main.index', page=clips.prev_num) if clips.has_prev else None
    return render_template("main/index.html", title=_('Home Page'), form=form, clips=clips, next_url=next_url, prev_url=prev_url)


@bp.route('/explore')
@login_required
def explore():
    page = request.args.get('page', 1, type=int)
    query = sa.select(Clip).order_by(Clip.created_at.desc())
    clips = db.paginate(query, page=page, per_page=current_app.config['CLIPS_PER_PAGE'], error_out=False)
    next_url = url_for('main.explore', page=clips.next_num) if clips.has_next else None
    prev_url = url_for('main.explore', page=clips.prev_num) if clips.has_prev else None
    return render_template('main/index.html', title=_('Explore'), clips=clips, next_url=next_url, prev_url=prev_url)


@bp.route('/user/<username>')
@login_required
def user(username):
    user = db.first_or_404(sa.select(User).where(User.username == username))
    page = request.args.get('page', 1, type=int)
    query = user.clips.select().order_by(Clip.created_at.desc())
    clips = db.paginate(query, page=page, per_page=current_app.config['CLIPS_PER_PAGE'], error_out=False)
    next_url = url_for('main.user', username=user.username, page=clips.next_num) if clips.has_next else None
    prev_url = url_for('main.user', username=user.username, page=clips.prev_num) if clips.has_prev else None
    form = EmptyForm()
    return render_template('main/user.html', title=_('User: %(username)s', username=user.username), user=user, clips=clips, next_url=next_url, prev_url=prev_url, form=form)


@bp.route('/edit_profile', methods=['GET', 'POST'])
@login_required
def edit_profile():
    form = EditProfileForm(current_user.username)
    if form.validate_on_submit():
        current_user.username = form.username.data
        current_user.about_me = form.about_me.data
        db.session.commit()
        flash(_('Your changes have been saved.'))
        return redirect(url_for('main.edit_profile'))
    elif request.method == 'GET':
        form.username.data = current_user.username
        form.about_me.data = current_user.about_me
    return render_template('main/edit_profile.html', title=_('Edit Profile'), form=form)


@bp.route('/follow/<username>', methods=['POST'])
@login_required
def follow(username):
    form = EmptyForm()
    if form.validate_on_submit():
        user = db.session.scalar(
            sa.select(User).where(User.username == username))
        if user is None:
            flash(_(f'User %(username)s not found.', username=username))
            return redirect(url_for('main.index'))
        if user == current_user:
            flash(_('You cannot follow yourself!'))
            return redirect(url_for('main.user', username=username))
        current_user.follow(user)
        db.session.commit()
        flash(_(f'You are following %(username)s!', username=username))
        return redirect(url_for('main.user', username=username))
    else:
        return redirect(url_for('main.index'))


@bp.route('/unfollow/<username>', methods=['POST'])
@login_required
def unfollow(username):
    form = EmptyForm()
    if form.validate_on_submit():
        user = db.session.scalar(
            sa.select(User).where(User.username == username))
        if user is None:
            flash(_(f'User %(username)s not found.', username=username))
            return redirect(url_for('main.index'))
        if user == current_user:
            flash(_('You cannot unfollow yourself!'))
            return redirect(url_for('user', username=username))
        current_user.unfollow(user)
        db.session.commit()
        flash(_(f'You are following %(username)s!', username=username))
        return redirect(url_for('main.user', username=username))
    else:
        return redirect(url_for('main.index'))


@bp.route('/translate', methods=['POST'])
@login_required
def translate_text():
    data = request.get_json()
    return {'text': translate(data['text'], data['source_language'], data['dest_language'])}

@bp.route('/search')
@login_required
def search():
    if not g.search_form.validate():
        return redirect(url_for('main.explore'))
    page = request.args.get('page', 1, type=int)
    search_result = Clip.query.msearch(g.search_form.q.data)
    total = search_result.count()
    pagination = search_result.paginate(page=page, per_page=current_app.config['CLIPS_PER_PAGE'])
    clips = pagination.items
    next_url = url_for('main.search', q=g.search_form.q.data, page=page + 1) if total > page * current_app.config['CLIPS_PER_PAGE'] else None
    prev_url = url_for('main.search', q=g.search_form.q.data, page=page - 1) if page > 1 else None
    return render_template('main/search.html', title=_('Search'), clips=clips, next_url=next_url, prev_url=prev_url)