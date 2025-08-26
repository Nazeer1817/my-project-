from django.shortcuts import render, redirect
from django.contrib import messages
from django.conf import settings
from django.core.files.storage import FileSystemStorage
from django.http import HttpResponse
import pymysql
import joblib
import datetime
import pytesseract
import re
import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
import speech_recognition as sr

# Load classifier
svm_classifier = joblib.load('svmClassifier.pkl')

# Helper Functions
def predict(textdata, classifier):
    text_processed = textdata
    X = [text_processed]
    sentiment = classifier.predict(X)
    return sentiment[0]

def predictSentiment(textdata):
    result = predict(textdata, svm_classifier)
    return "Positive" if result == 1 else "Negative"

# Views
def index(request):
    return render(request, 'index.html')

def UploadPost(request):
    return render(request, 'UploadPost.html')

def Register(request):
    return render(request, 'Register.html')

def Admin(request):
    return render(request, 'Admin.html')

def Login(request):
    return render(request, 'Login.html')

def SendMotivatedPost(request):
    return render(request, 'SendMotivatedPost.html')

def ViewUsers(request):
    try:
        con = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='root', database='depression')
        cur = con.cursor()
        cur.execute("SELECT * FROM users")
        rows = cur.fetchall()
        strdata = '<table border=1 align=center width=100%><tr><th>Username</th><th>Password</th><th>Contact No</th><th>Email</th><th>Address</th></tr>'
        for row in rows:
            strdata += f"<tr><td>{row[0]}</td><td>{row[1]}</td><td>{row[2]}</td><td>{row[3]}</td><td>{row[4]}</td></tr>"
        context = {'data': strdata}
        return render(request, 'ViewUsers.html', context)
    except Exception as e:
        return HttpResponse(f"Database Error: {e}")

def ViewPosts(request):
    try:
        con = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='root', database='depression')
        cur = con.cursor()
        cur.execute("SELECT * FROM postdata")
        rows = cur.fetchall()
        positive, negative = 0, 0
        strdata = '<table border=1 align=center width=100%><tr><th>Username</th><th>Post Data</th><th>Post Time</th><th>Depression</th><th>Motivated Post</th></tr>'
        for row in rows:
            if row[3] == 'Negative':
                negative += 1
            else:
                positive += 1
            strdata += f"<tr><td>{row[0]}</td><td>{row[1]}</td><td>{row[2]}</td><td>{row[3]}</td><td>{row[4]}</td></tr>"

        # Plot chart
        plt.bar(['Depression Posts', 'Non Depression Post'], [negative, positive])
        plt.title('Depression Detection Summary')
        plt.show()

        context = {'data': strdata}
        return render(request, 'ViewPosts.html', context)
    except Exception as e:
        return HttpResponse(f"Error: {e}")

def MotivatedText(request):
    username = request.session.get('username')
    try:
        con = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='root', database='depression')
        cur = con.cursor()
        cur.execute("SELECT * FROM postdata WHERE username=%s", (username,))
        rows = cur.fetchall()
        strdata = '<table border=1 align=center width=100%><tr><th>Username</th><th>Post Data</th><th>Post Time</th><th>Depression</th><th>Motivated Post</th></tr>'
        for row in rows:
            strdata += f"<tr><td>{row[0]}</td><td>{row[1]}</td><td>{row[2]}</td><td>{row[3]}</td><td>{row[4]}</td></tr>"
        context = {'data': strdata}
        return render(request, 'MotivatedText.html', context)
    except Exception as e:
        return HttpResponse(f"Database error: {e}")

def ViewMotivatedPost(request):
    try:
        con = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='root', database='depression')
        cur = con.cursor()
        cur.execute("SELECT * FROM postdata WHERE motivate_post != 'Pending'")
        rows = cur.fetchall()
        strdata = '<table border=1 align=center width=100%><tr><th>Username</th><th>Post Data</th><th>Post Time</th><th>Depression</th><th>Motivated Post</th></tr>'
        for row in rows:
            strdata += f"<tr><td>{row[0]}</td><td>{row[1]}</td><td>{row[2]}</td><td>{row[3]}</td><td>{row[4]}</td></tr>"
        context = {'data': strdata}
        return render(request, 'ViewMotivatedPost.html', context)
    except Exception as e:
        return HttpResponse(f"Database error: {e}")

def SearchFriends(request):
    username = request.session.get('username')
    try:
        con = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='root', database='depression')
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE username != %s", (username,))
        rows = cur.fetchall()
        strdata = '<table border=1 align=center width=100%><tr><th>Username</th><th>Contact No</th><th>Email</th><th>Address</th></tr>'
        for row in rows:
            strdata += f"<tr><td>{row[0]}</td><td>{row[2]}</td><td>{row[3]}</td><td>{row[4]}</td></tr>"
        context = {'data': strdata}
        return render(request, 'SearchFriends.html', context)
    except Exception as e:
        return HttpResponse(f"Database error: {e}")

def UserLogin(request):
    if request.method == 'POST':
        username = request.POST['t1']
        password = request.POST['t2']
        con = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='root', database='depression')
        cur = con.cursor()
        cur.execute("SELECT * FROM users WHERE username=%s AND password=%s", (username, password))
        if cur.fetchone():
            request.session['username'] = username
            return render(request, 'UserScreen.html', {'data': f'Welcome {username}'})
        else:
            return render(request, 'Login.html', {'data': 'Login failed'})

def Signup(request):
    if request.method == 'POST':
        username = request.POST['t1']
        password = request.POST['t2']
        contact = request.POST['t3']
        email = request.POST['t4']
        address = request.POST['t5']
        try:
            con = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='root', database='depression')
            cur = con.cursor()
            cur.execute("INSERT INTO users(username, password, contact_no, email, address) VALUES (%s, %s, %s, %s, %s)",
                        (username, password, contact, email, address))
            con.commit()
            return render(request, 'Register.html', {'data': 'Signup successful'})
        except Exception as e:
            return render(request, 'Register.html', {'data': f'Error: {e}'})

def AdminLogin(request):
    if request.method == 'POST':
        username = request.POST['t1']
        password = request.POST['t2']
        if username == 'admin' and password == 'admin':
            return render(request, 'AdminScreen.html', {'data': 'Welcome admin'})
        return render(request, 'Admin.html', {'data': 'Login failed'})

def SendMotivatedPostData(request):
    if request.method == 'POST':
        username = request.POST['t1']
        post_time = request.POST['t2']
        motivated_text = request.POST['t3']
        con = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='root', database='depression')
        cur = con.cursor()
        cur.execute("UPDATE postdata SET motivate_post=%s WHERE username=%s AND post_time=%s AND motivate_post='Pending'",
                    (motivated_text, username, post_time))
        con.commit()
        return render(request, 'SendMotivatedPost.html', {'data': f'Motivated text sent to {username}'})

def UploadPostData(request):
    if request.method == 'POST' and request.FILES.get('t1'):
        uploaded_file = request.FILES['t1']
        fs = FileSystemStorage()
        name = fs.save(uploaded_file.name, uploaded_file)
        file_path = fs.path(name)

        text = ''
        if name.lower().endswith('.txt'):
            with open(file_path, 'r') as f:
                text = f.read()
        elif name.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
            text = pytesseract.image_to_string(Image.open(file_path))
        elif name.lower().endswith('.wav'):
            recognizer = sr.Recognizer()
            with sr.AudioFile(file_path) as source:
                audio = recognizer.record(source)
            try:
                text = recognizer.recognize_google(audio)
            except:
                text = "Could not transcribe audio"

        username = request.session.get('username', 'unknown')
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sentiment = predictSentiment(text.lower())
        con = pymysql.connect(host='127.0.0.1', port=3306, user='root', password='root', database='depression')
        cur = con.cursor()
        cur.execute("INSERT INTO postdata(username, post_data, post_time, depression, motivate_post) VALUES (%s, %s, %s, %s, %s)",
                    (username, text, timestamp, sentiment, 'Pending'))
        con.commit()

        return render(request, 'UploadPost.html', {'data': f'Detected Sentiment: {sentiment}'})
