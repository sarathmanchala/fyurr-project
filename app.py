#----------------------------------------------------------------------------#
# Imports
#----------------------------------------------------------------------------#

import json
import dateutil.parser
import babel
from flask import Flask, render_template, request, Response, flash, redirect, url_for
from flask_migrate import Migrate
from flask_moment import Moment
from flask_sqlalchemy import SQLAlchemy
import logging
from logging import Formatter, FileHandler
from flask_wtf import Form
from sqlalchemy import func
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import joinedload
from forms import *
from extensions import db
#----------------------------------------------------------------------------#
# App Config.
#----------------------------------------------------------------------------#
app = Flask(__name__)
moment = Moment(app)
app.config.from_object('config')
app.config['SECRET_KEY'] = 'supersecretkey'
db.init_app(app)
migrate = Migrate(app, db)
from models import *

# TODO: connect to a local postgresql database

#----------------------------------------------------------------------------#
# Models.
#----------------------------------------------------------------------------#
from datetime import datetime

# Filters.
#----------------------------------------------------------------------------#

def format_datetime(value, format='medium'):
    if value is None:
        return ""

    if format == 'full':
        format = "EEEE MMMM d, y 'at' h:mma"
    elif format == 'medium':
        format = "EE MM dd, y h:mma"

    return babel.dates.format_datetime(value, format, locale='en')

app.jinja_env.filters['datetime'] = format_datetime

#----------------------------------------------------------------------------#
# Controllers.
#----------------------------------------------------------------------------#

@app.route('/')
def index():
  return render_template('pages/home.html')


#  Venues
#  ----------------------------------------------------------------

@app.route('/venues')
def venues():
    venues_data = db.session.query(
        Venue.city,
        Venue.state,
        Venue.id,
        Venue.name,
        func.count(Show.id).filter(
            Show.start_time > datetime.utcnow()
        ).label('num_upcoming_shows')
    ).outerjoin(Show).group_by(
        Venue.id, Venue.city, Venue.state, Venue.name
    ).all()

    areas = {}

    for city, state, venue_id, name, upcoming_count in venues_data:
        key = (city, state)

        if key not in areas:
            areas[key] = {
                "city": city,
                "state": state,
                "venues": []
            }

        areas[key]["venues"].append({
            "id": venue_id,
            "name": name,
            "num_upcoming_shows": upcoming_count
        })

    return render_template('pages/venues.html', areas=list(areas.values()))


@app.route('/venues/search', methods=['POST'])
def search_venues():
    search_term = request.form.get("search_term", "")
    search_response = Venue.query.filter(Venue.name.ilike(f"%{search_term}%")).all()
    searchResults = []
    for venue in search_response:
        searchResults.append({
            "id": venue.id,
            "name": venue.name,
            "num_upcoming_shows": len(Venue.query.join(Show).filter(Show.start_time > datetime.utcnow(),
                                                                     Show.venue_id == venue.id).all())
        })
        print(searchResults)
    response = {
        "count": len(search_response),
        "data" : searchResults
    }
    return render_template("pages/search_venues.html", results=response, search_term=search_term)


@app.route('/venues/<int:venue_id>')
def show_venue(venue_id):
    venue = Venue.query.options(
        joinedload(Venue.shows).joinedload(Show.artist)
    ).get_or_404(venue_id)

    past_shows = []
    upcoming_shows = []

    for show in venue.shows:
        show_data = {
            "artist_id": show.artist.id,
            "artist_name": show.artist.name,
            "artist_image_link": show.artist.image_link,
            "start_time": show.start_time.isoformat()
        }

        if show.start_time < datetime.utcnow():
            past_shows.append(show_data)
        else:
            upcoming_shows.append(show_data)

    data = {
        "id": venue.id,
        "name": venue.name,
        "genres": venue.genres,
        "address": venue.address,
        "city": venue.city,
        "state": venue.state,
        "phone": venue.phone,
        "website": venue.website_link,
        "facebook_link": venue.facebook_link,
        "seeking_talent": venue.seeking_for_artist,
        "seeking_description": venue.seeking_description,
        "image_link": venue.image_link,
        "upcoming_shows": upcoming_shows,
        "upcoming_shows_count": len(upcoming_shows),
        "past_shows": past_shows,
        "past_shows_count": len(past_shows)
    }

    return render_template("pages/show_venue.html", venue=data)

#  Create Venue
#  ----------------------------------------------------------------

@app.route('/venues/create', methods=['GET'])
def create_venue():
    form = VenueForm()

    if form.validate_on_submit():
        try:
            venue = Venue(
                name=form.name.data,
                city=form.city.data,
                state=form.state.data,
                address=form.address.data,
                phone=form.phone.data,
                image_link=form.image_link.data,
                facebook_link=form.facebook_link.data,
                genres=form.genres.data,
                website_link=form.website_link.data,
                seeking_for_artist=form.seeking_for_artist.data,
                seeking_description=form.seeking_description.data
            )

            db.session.add(venue)
            db.session.commit()

            flash(f"Venue {venue.name} was successfully listed!")
            return redirect(url_for('index'))

        except Exception as e:
            db.session.rollback()
            print(e)
            flash("An error occurred")

    return render_template('forms/new_venue.html', form=form)

    return render_template('pages/home.html')
@app.route('/venues/create', methods=['POST'])
def create_venue_submission():
    venue_form = VenueForm()
    # venue_form.validate()
    name = venue_form.name.data
    phone = venue_form.phone.data
    address = venue_form.address.data
    city = venue_form.city.data
    image_url = venue_form.image_link.data
    facebook_url = venue_form.facebook_link.data
    state = venue_form.state.data
    genres = venue_form.genres.data
    seeking_talent = venue_form.seeking_talent.data
    seeking_description = venue_form.seeking_description.data
    website = venue_form.website_link.data

    # DONE: insert form data as a new Venue record in the db, instead
    venue = Venue(name=name, city=city, state=state, address=address, phone=phone, image_link=image_url,
                  facebook_link=facebook_url, genres=genres,
                  website_link=website, seeking_for_artist=seeking_talent,
                  seeking_description=seeking_description)
    try:
        db.session.add(venue)
        db.session.commit()
        # on successful db insert, flash success
        flash("Venue " + name + " was successfully listed!")
        # Done: modify data to be the data object returned from db insertion
    except Exception as e:
        # Done: on unsuccessful db insert, flash an error instead.
        # e.g., flash("An error occurred. Venue " + data.name + " could not be listed.")
        # see: http://flask.pocoo.org/docs/1.0/patterns/flashing/
        db.session.rollback()
        flash("An error occurred. Venue " +
              name + " could not be listed.")
        db.session.flush()
        print(e)
    return render_template("pages/home.html")

@app.route('/venues/<venue_id>', methods=['DELETE'])
def delete_venue(venue_id):
    try:
        venue = Venue.query.filter_by(id=venue_id).first()
        db.session.delete(venue)
        db.session.commit()
    except:
        db.session.rollback()
        db.session.close()

        # BONUS CHALLENGE: Implement a button to delete a Venue on a Venue Page, have it so that
        # clicking that button delete it from the db then redirect the user to the homepage
    return redirect(url_for("index"))


#  Artists
#  ----------------------------------------------------------------
@app.route('/artists')
def artists():
  # TODO: replace with real data returned from querying the database
  all_artist = []
  try:
      all_artist = Artist.query.all()
  except Exception as e:
      db.session.rollback()
      db.session.close()
  data = []
  if all_artist:
      for artist in all_artist:
          data.append({"id": artist.id, "name": artist.name})
  return render_template("pages/artists.html", artists=all_artist)

@app.route('/artists/search', methods=['POST'])
def search_artists():
    search_term = request.form.get("search_term", "")

    artists = Artist.query.filter(
        Artist.name.ilike(f"%{search_term}%")
    ).all()

    data = []

    for artist in artists:
        upcoming_count = db.session.query(func.count(Show.id)).filter(
            Show.artist_id == artist.id,
            Show.start_time > datetime.utcnow()
        ).scalar()

        data.append({
            "id": artist.id,
            "name": artist.name,
            "num_upcoming_shows": upcoming_count
        })


@app.route('/artists/<int:artist_id>')
def show_artist(artist_id):
  # shows the artist page with the given artist_id
  # TODO: replace with real artist data from the artist table, using artist_id
  shows = db.session.query(Show).filter(Show.artist_id == artist_id).all()
  venue_past_shows = []
  venue_up_shows = []
  artist = Artist.query.filter_by(id=artist_id).first()
  # shows the venue page with the given venue_id
  # TODO: replace with real venue data from the venues table, using venue_id
  data = None

  for show in shows:
      venue = Venue.query.filter_by(id=show.venue_id).first()
      start_time = format_datetime(show.start_time)

      venue_show = {
          "venue_id": venue.id,
          "venue_name": venue.name,
          "venue_image_link": venue.image_link,
          "start_time": show.start_time
      }
      if show.start_time >= datetime.utcnow():
          venue_up_shows.append(venue_show)
      elif show.start_time < datetime.utcnow():
          venue_past_shows.append(venue_show)

  data = {
      "id": artist.id,
      "name": artist.name,
      "genres": artist.genres,
      "city": artist.city,
      "state": artist.state,
      "phone": artist.phone,
      "facebook_link": artist.facebook_link,
      "website": artist.website_link,
      "image_link": artist.image_link,
      "seeking_venue": artist.seeking_for_venue,
      "seeking_description": artist.seeking_description,
      "upcoming_shows_count": len(venue_up_shows),
      "upcoming_shows": venue_up_shows,
      "past_shows": venue_past_shows,
      "past_shows_count": len(venue_past_shows),

  }
  return render_template("pages/show_artist.html", artist=data)

#  Update
#  ----------------------------------------------------------------
@app.route('/artists/<int:artist_id>/edit', methods=['GET'])
def edit_artist(artist_id):
    form = ArtistForm()
    artist = Artist.query.filter_by(id=artist_id).first()

    form.name.data = artist.name
    form.genres.data = artist.genres
    form.city.data = artist.city
    form.state.data = artist.state
    form.phone.data = artist.phone
    form.website_link.data = artist.website_link
    form.facebook_link.data = artist.facebook_link
    # TODO: populate form with fields from artist with ID <artist_id>
    return render_template("forms/edit_artist.html",
                           form=form, artist=artist)


@app.route('/artists/<int:artist_id>/edit', methods=['POST'])
def edit_artist_submission(artist_id):
    form = ArtistForm()

    artist = Artist.query.filter_by(id=artist_id).first()

    artist.name = form.name.data
    artist.genres = form.genres.data
    artist.city = form.city.data
    artist.state = form.state.data
    artist.phone = form.phone.data
    artist.website_link = form.website_link.data
    artist.facebook_link = form.facebook_link.data

    db.session.add(artist)
    db.session.commit()
    return redirect(url_for('bp.show_artist', artist_id=artist_id))


@app.route('/venues/<int:venue_id>/edit', methods=['GET'])
def edit_venue(venue_id):
    form = VenueForm()
    venue = Venue.query.filter_by(id=venue_id).first()

    form.name.data = venue.name
    form.genres.data = venue.genres
    form.city.data = venue.city
    form.state.data = venue.state
    form.address.data = venue.address
    form.phone.data = venue.phone
    form.website_link.data = venue.website_link
    form.facebook_link.data = venue.facebook_link

    # DONE: populate form with values from venue with ID <venue_id>
    return render_template('forms/edit_venue.html', form=form, venue=venue)

@app.route('/venues/<int:venue_id>/edit', methods=['POST'])
def edit_venue_submission(venue_id):
    form = VenueForm()
    venue = Venue.query.filter_by(id=venue_id).first()

    venue.name = form.name.data
    venue.genres = form.genres.data
    venue.city = form.city.data
    venue.state = form.state.data
    venue.phone = form.phone.data
    venue.address = form.address.data
    venue.website_link = form.website_link.data
    venue.facebook_link = form.facebook_link.data

    db.session.add(venue)
    db.session.commit()
    return redirect(url_for('app.show_venue', venue_id=venue_id))


#  Create Artist
#  ----------------------------------------------------------------

@app.route('/artists/create', methods=['GET'])
def create_artist_form():
  form = ArtistForm()
  return render_template('forms/new_artist.html', form=form)

@app.route('/artists/create', methods=['POST'])
def create_artist_submission():
    # called upon submitting the new artist listing form
    # TODO: insert form data as a new Venue record in the db, instead
    artist_form = ArtistForm()

    name = artist_form.name.data
    phone = artist_form.phone.data
    city = artist_form.city.data
    image_url = artist_form.image_link.data
    facebook_url = artist_form.facebook_link.data
    state = artist_form.state.data
    genres = artist_form.genres.data
    website = artist_form.website_link.data
    seeking_venue = artist_form.seeking_venue.data
    seeking_description = artist_form.seeking_description.data
    artist = Artist(name=name, city=city, state=state, phone=phone,
                    website_link=website, genres=genres, image_link=image_url,
                    facebook_link=facebook_url, seeking_for_venue=seeking_venue,
                    seeking_description=seeking_description)
    # TODO: modify data to be the data object returned from db insertion(DONE)
    try:
        db.session.add(artist)
        db.session.commit()
        flash("Artist " + artist.name + " was successfully listed!")
    except Exception as e:
        db.session.rollback()
        db.session.flush()
        flash("An error occurred. Artist " +
              artist.name + " could not be listed.")
        # TODO: on unsuccessful db insert, flash an error instead.
        # e.g., flash("An error occurred. Artist " + data.name + " could not be listed.")
        # on successful db insert, flash success
        print(e)
    return render_template("pages/home.html")


#  Shows
#  ----------------------------------------------------------------

@app.route('/shows')
def shows():
    shows_data = db.session.query(Show).join(Venue).join(Artist).all()

    data = []

    for show in shows_data:
        data.append({
            "venue_id": show.venue.id,
            "venue_name": show.venue.name,
            "artist_id": show.artist.id,
            "artist_name": show.artist.name,
            "artist_image_link": show.artist.image_link,
            "start_time": show.start_time
        })

    return render_template("pages/shows.html", shows=data)

@app.route('/shows/create')
def create_shows():
  # renders form. do not touch.
  form = ShowForm()
  return render_template('forms/new_show.html', form=form)

@app.route('/shows/create', methods=['POST'])
def create_show_submission():
  # called to create new shows in the db, upon submitting new show listing form
  # TODO: insert form data as a new Show record in the db, instead

  # on successful db insert, flash success
  show_form = ShowForm()

  artist_id = show_form.artist_id.data
  venue_id = show_form.venue_id.data
  start_time = show_form.start_time.data

  show = Show(artist_id=artist_id,venue_id=venue_id, start_time=start_time)
  try:
      db.session.add(show)
      db.session.commit()
      # on successful db insert, flash success
      flash("Show was successfully listed!")
  except Exception as e:
      flash("An error occurred. Show could not be listed.")
      db.session.rollback()
      db.session.flush()
      print(e)
  return render_template("pages/home.html")

@app.errorhandler(404)
def not_found_error(error):
    return render_template('errors/404.html'), 404

@app.errorhandler(500)
def server_error(error):
    return render_template('errors/500.html'), 500


if not app.debug:
    file_handler = FileHandler('error.log')
    file_handler.setFormatter(
        Formatter('%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]')
    )
    app.logger.setLevel(logging.INFO)
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.info('errors')

#----------------------------------------------------------------------------#
# Launch.
#----------------------------------------------------------------------------#

# Default port:
if __name__ == '__main__':
    app.run()

# Or specify port manually:
'''
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
'''

