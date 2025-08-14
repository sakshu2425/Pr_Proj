from flask import Flask, render_template, request, redirect, url_for, session
from facebook_utils import get_facebook_info
from googleapiclient.discovery import build
from playwright.sync_api import sync_playwright
from sklearn.linear_model import LinearRegression
import numpy as np
import re

app = Flask(__name__)
app.secret_key = 'your_secret_key'

# -------------------------------
# 🔑 YouTube API Setup
# -------------------------------
API_KEY = 'AIzaSyC3Iq5dxjBuKdP3r-RxlaTVfpdNZpIfpuM'
youtube = build('youtube', 'v3', developerKey=API_KEY)

# -------------------------------
# 🤖 YouTube ML Model Training (Dummy Data)
# -------------------------------
X_train = np.array([
    [100, 1_000_000],
    [200, 3_000_000],
    [300, 5_000_000],
    [400, 8_000_000],
    [500, 10_000_000],
    [600, 13_000_000],
])
y_train = np.array([20000, 50000, 80000, 120000, 150000, 180000])
ml_model = LinearRegression()
ml_model.fit(X_train, y_train)

# -------------------------------
# 🤖 Instagram ML Model Training (Dummy Data)
# -------------------------------
X_ig = np.array([
    [10, 50],
    [50, 100],
    [100, 150],
    [150, 200],
    [200, 300],
    [300, 400]
])
y_ig = np.array([500, 2500, 5000, 9000, 15000, 25000])
ig_model = LinearRegression()
ig_model.fit(X_ig, y_ig)

# -------------------------------
# 📸 Instagram Info Fetching + ML
# -------------------------------
def get_instagram_info(username, use_ml=False):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/115.0 Safari/537.36"
        ))
        page = context.new_page()

        url = f"https://www.instagram.com/{username.strip('@')}/"
        try:
            page.goto(url, timeout=60000)
            page.wait_for_timeout(6000)


            bio = page.locator('meta[name="description"]').get_attribute("content")
            bio_text = bio.strip() if bio else "Unavailable"

            # Parse followers and posts from bio_text
            followers_match = re.search(r"([\d.,]+)\s*[mMkK]?\s*Followers", bio_text, re.IGNORECASE)
            posts_match = re.search(r"([\d.,]+)\s*[mMkK]?\s*Posts", bio_text, re.IGNORECASE)

            followers = followers_match.group(1) if followers_match else "Unavailable"
            posts = posts_match.group(1) if posts_match else "Unavailable"
            try:
                post_count = int(posts.replace(",", "")) if posts != "Unavailable" else 0
            except Exception:
                post_count = 0

            # Extract only the actual bio text (after the dash)
            actual_bio = "Unavailable"
            if bio_text != "Unavailable":
                dash_split = bio_text.split(" - ", 1)
                if len(dash_split) == 2:
                    actual_bio = dash_split[1].strip()
                else:
                    actual_bio = bio_text.strip()

            bio_length = len(actual_bio) if actual_bio != "Unavailable" else 0

            result = {
                "followers": followers,
                "posts": str(post_count),
                "bio": actual_bio
            }

            if use_ml and actual_bio != "Unavailable":
                predicted = int(ig_model.predict([[post_count, bio_length]])[0])
                result["predicted_followers"] = predicted

            return result

        except Exception as e:
            print("Error:", e)
        finally:
            browser.close()

        return {
            "followers": "Unavailable",
            "posts": "Unavailable",
            "bio": "Unavailable"
        }

# -------------------------------
# 📊 YouTube Stats + ML Prediction
# -------------------------------
def get_channel_statistics_by_name(channel_name, use_ml=False):
    try:
        search_response = youtube.search().list(
            q=channel_name,
            type='channel',
            part='snippet',
            maxResults=1
        ).execute()

        if not search_response['items']:
            return None

        channel_id = search_response['items'][0]['snippet']['channelId']

        stats_response = youtube.channels().list(
            part='snippet,statistics',
            id=channel_id
        ).execute()

        channel_data = stats_response['items'][0]
        snippet = channel_data['snippet']
        stats = channel_data['statistics']

        total_views = int(stats.get('viewCount', 0))
        total_videos = int(stats.get('videoCount', 0))
        actual_subs = int(stats.get('subscriberCount', 0))

        result = {
            'Channel Name': snippet.get('title'),
            'Description': snippet.get('description'),
            'Subscribers (Actual)': actual_subs,
            'Total Views': total_views,
            'Total Videos': total_videos
        }

        if use_ml:
            predicted_subs = int(ml_model.predict([[total_videos, total_views]])[0])
            result['Predicted Subscribers (ML)'] = predicted_subs

        return result

    except Exception as e:
        return {"Error": str(e)}

# -------------------------------
# 🔐 Auth & Routing
# -------------------------------
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        if request.form['username'] == 'admin' and request.form['password'] == '1234':
            session['user'] = 'admin'
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Invalid credentials')
    return render_template('login.html')

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':
        if 'channel_name' in request.form:
            channel_name = request.form['channel_name']
            use_ml = 'ml_predict' in request.form
            stats = get_channel_statistics_by_name(channel_name, use_ml)
            return render_template('result.html', stats=stats, channel_name=channel_name)

        elif 'instagram_username' in request.form:
            insta_username = request.form['instagram_username']
            use_ml_ig = 'ml_predict_instagram' in request.form
            insta_info = get_instagram_info(insta_username, use_ml_ig)
            return render_template('result_instagram.html', username=insta_username, info=insta_info)

        elif 'facebook_page' in request.form:
            facebook_page = request.form['facebook_page']
            facebook_info = get_facebook_info(facebook_page)
            return render_template('result_facebook.html', page=facebook_page, info=facebook_info)

    return render_template('dashboard.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

if __name__ == '__main__':
    app.run(debug=True)
