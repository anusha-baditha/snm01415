from flask import Flask,request,render_template,redirect,url_for,flash,session,send_file
from flask_session import Session
from otp import genotp
from cmail import send_mail
from mysql.connector import (connection)
from stoken import endata,dndata
import flask_excel as excel
from io import BytesIO
import mimetypes
import re
mydb=connection.MySQLConnection(user='root',password='admin',host='localhost',database='snmprjdb')
app=Flask(__name__)
excel.init_excel(app)
app.secret_key='code@456'
app.config['SESSION_TYPE']='filesystem'
Session(app)
@app.route('/')
def home():
    return render_template('welcome.html')
@app.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        username=request.form['username']
        email_id=request.form['email'] #user email #anusha@codegnan.com
        password=request.form['password']
        print(request.form)
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from users where user_email=%s',[email_id])
            count_email=cursor.fetchone()  #(1,) or (0,)
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not take user details')
            return redirect(url_for('register'))
        else:
            if count_email[0]==0:
                gotp=genotp() 
                userdata={'username':username,'useremail':email_id,'userpassword':password,'userotp':gotp}
                subject='OTP verification for SNM App'
                body=f'Use the given otp for snm registration {gotp}'
                send_mail(to=email_id,subject=subject,body=body)
                return redirect(url_for('otpverify',server_otp=endata(data=userdata)))
            elif count_email[0]==1:
                flash('email already existed pls give new email')

    return render_template('register.html')
@app.route('/otpverify/<server_otp>',methods=['GET','POST'])
def otpverify(server_otp):
    if request.method=='POST':
        user_otp=request.form['otp1']+request.form['otp2']+request.form['otp3']+request.form['otp4']+request.form['otp5']+request.form['otp6']
        try:
            decode_server_otp=dndata(data=server_otp) #{'username':username,'useremail':email_id,'userpassword':password,'userotp':gotp}
        except Exception as e:
            print(e)
            flash('verify otp failed')
            return redirect(url_for('otpverify',server_otp=server_otp))
        else:
            if user_otp==decode_server_otp['userotp']:
                cursor=mydb.cursor()
                cursor.execute('insert into users(username,user_email,user_password) values(%s,%s,%s)',[decode_server_otp['username'],decode_server_otp['useremail'],decode_server_otp['userpassword']])
                mydb.commit()
                cursor.close()
                flash('User details has been stored pls login')
                return redirect(url_for('login'))
            else:
                flash('otp was wrong')
    return render_template('otpverify.html')
@app.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        login_useremail=request.form['email']
        login_password=request.form['password']
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from users where user_email=%s',[login_useremail])
            email_count=cursor.fetchone() #(0,) or (1,) 
        except Exception as e:
            print(e)
            flash('could connect to server')
            return redirect(url_for('login'))
        else:
            if email_count[0]==1:
                cursor.execute('select user_password from users where user_email=%s',[login_useremail])
                stored_password=cursor.fetchone()
                if stored_password[0]==login_password:
                    session['user']=login_useremail   #creating session id 
                    return redirect(url_for('dashboard'))
                else:
                    flash('password wrong')
                    return redirect(url_for('login'))
            elif email_count[0]==0:
                flash('No email found pls check')
    return render_template('login.html')
@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')
@app.route('/addnotes',methods=['GET','POST'])
def addnotes():
    if session.get('user'):
        if request.method=='POST':
            notes_title=request.form['title']
            notes_description=request.form['description']
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('insert into notesdata(title,description,added_by) values(%s,%s,%s)',[notes_title,notes_description,session.get('user')])
                mydb.commit()
                cursor.close()
            except Exception as e:
                print(e)
                flash('Could not notes details')
                return redirect(url_for('addnotes'))
            else:
                flash('notes added successfully')
        return render_template('addnotes.html')
    else:
        flash('pls login first')
        return redirect(url_for('login'))
@app.route('/viewallnotes')
def viewallnotes():
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select nid,title,created_at from notesdata where added_by=%s',[session.get('user')])
            notes_data=cursor.fetchall() #[(1,'python','2025-11-07'),(2,'python','2025-11-07')]
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not fetch notes details')
            return redirect(url_for('viewallnotes'))
        else:
            return render_template('viewallnotes.html',notes_data=notes_data)
    else:
        flash('pls login first')
        return redirect(url_for('login'))
@app.route('/viewnotes/<nid>')
def viewnotes(nid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select nid,title,description,created_at from notesdata where added_by=%s and nid=%s',[session.get('user'),nid])
            notes_data=cursor.fetchone() #[(1,'python','2025-11-07'),]
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not fetch notes details')
            return redirect(url_for('viewallnotes'))
        else:
            return render_template('viewnotes.html',notes_data=notes_data)
    else:
        flash('pls login first')
        return redirect(url_for('login'))
@app.route('/delete_notes/<nid>')
def delete_notes(nid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('delete from notesdata where added_by=%s and nid=%s',[session.get('user'),nid])
            mydb.commit()
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not delete notes details')
            return redirect(url_for('viewallnotes'))
        else:
            flash(' notes deleted successfully')
            return redirect(url_for('viewallnotes'))
    else:
        flash('pls login first')
        return redirect(url_for('login'))
@app.route('/delete_file/<fid>')
def delete_file(fid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('delete from filesdata where added_by=%s and fid=%s',[session.get('user'),fid])
            mydb.commit()
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not delete file details')
            return redirect(url_for('viewallfiles'))
        else:
            flash(' file deleted successfully')
            return redirect(url_for('viewallfiles'))
    else:
        flash('pls login first')
        return redirect(url_for('login'))
@app.route('/update_notes/<nid>',methods=['GET','PUT'])
def update_notes(nid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select nid,title,description,created_at from notesdata where added_by=%s and nid=%s',[session.get('user'),nid])
            notes_data=cursor.fetchone() #[(1,'python','2025-11-07'),]
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not fetch notes details')
            return redirect(url_for('viewallnotes'))
        else:
            if request.method=='PUT':
                print(request.get_json())
                updated_title=request.get_json()['title']
                updated_description=request.get_json()['description']
                try:
                    cursor=mydb.cursor(buffered=True)
                    cursor.execute('update notesdata set title=%s,description=%s where added_by=%s and nid=%s',[updated_title,updated_description,session.get('user'),nid])
                    notes_data=cursor.fetchone() 
                    mydb.commit()
                    cursor.close()
                except Exception as e:
                    print(e)
                    flash('could update notes details')
                    return redirect(url_for('viewallnotes'))
                else:
                    return 'ok'
            return render_template('updatenotes.html',notes_data=notes_data)
    else:
        flash('pls login first')
        return redirect(url_for('login'))
@app.route('/getexceldata')
def getexceldata():
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select nid,title,description,created_at from notesdata where added_by=%s',[session.get('user')])
            notes_data=cursor.fetchall() #[(1,'python','2025-11-07'),(2,'python','2025-11-07')]
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not fetch notes details')
            return redirect(url_for('viewallnotes'))
        else:
            columns=['Notes_id,Title,Description,Created_at']
            array_data=[list(i) for i in notes_data]
            array_data.insert(0,columns)
            return excel.make_response_from_array(array_data, "xlsx", file_name="my_data")
    else:
        flash('pls login first')
        return redirect(url_for('login'))
@app.route('/uploadfile',methods=['GET','POST']) 
def uploadfile():
    if session.get('user'):
        if request.method=='POST':
            user_filedata=request.files['file']
            file_data=user_filedata.read()
            filename=user_filedata.filename
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('insert into filesdata(filename,filedata,added_by) values(%s,%s,%s)',[filename,file_data,session.get('user')])
                mydb.commit()
                cursor.close()
            except Exception as e:
                print(e)
                flash('could upload file')
                return redirect(url_for('uploadfile'))
            else:
                flash('file uploaded successfully')
        return render_template('uploadfile.html') 
    else:
        flash('pls login first ')
        return redirect(url_for('login'))
@app.route('/viewallfiles')
def viewallfiles():
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select fid,filename,created_at from filesdata where added_by=%s ',[session.get('user')])
            files_data=cursor.fetchall() 
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not fetch files details')
            return redirect(url_for('dashboard'))
        else:
            return render_template('viewallfiles.html',files_data=files_data)
    else:
        flash('pls login first')
        return redirect(url_for('login'))    
@app.route('/viewfiledata/<fid>')
def viewfiledata(fid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select fid,filename,filedata,created_at from filesdata where added_by=%s and fid=%s',[session.get('user'),fid])
            file_data=cursor.fetchone() 
            mime_type, encoding = mimetypes.guess_type(file_data[1])
            print(f"MIME Type: {mime_type}")
            print(f"Encoding: {encoding}")

            fdata=BytesIO(file_data[2])
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not fetch file details')
            return redirect(url_for('viewallfiles'))
        else:
            return send_file(fdata, mimetype=mime_type,as_attachment=False,download_name='file_content')
    else:
        flash('pls login first')
        return redirect(url_for('login'))
@app.route('/downloadfiledata/<fid>')
def downloadfiledata(fid):
    if session.get('user'):
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select fid,filename,filedata,created_at from filesdata where added_by=%s and fid=%s',[session.get('user'),fid])
            file_data=cursor.fetchone() 
            mime_type, encoding = mimetypes.guess_type(file_data[1])
            print(f"MIME Type: {mime_type}")
            print(f"Encoding: {encoding}")

            fdata=BytesIO(file_data[2])
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not fetch file details')
            return redirect(url_for('viewallfiles'))
        else:
            return send_file(fdata, mimetype=mime_type,as_attachment=True,download_name='file_content')
    else:
        flash('pls login first')
        return redirect(url_for('login'))
@app.route('/search',methods=['POST'])
def search():
    if session.get('user'):
        search_data=request.form['q'] #'python'   #''
        strg=['A-Za-z0-9']
        pattern=re.compile(f'^{strg}',re.IGNORECASE)
        if pattern.match(search_data):
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('select nid,title,created_at from notesdata where added_by=%s and title like %s',[session.get('user'),search_data+'%'])
                snotes_data=cursor.fetchall() #[(1,'python','2025-11-07'),(2,'python','2025-11-07')]
                cursor.close()
            except Exception as e:
                print(e)
                flash('could not fetch notes details')
                return redirect(url_for('viewallnotes'))
            else:
                return render_template('viewallnotes.html',notes_data=snotes_data)
        else:
            flash('Invalid search data')
            return redirect(url_for('dashboard'))
    else:
        flash('pls login first')
        return redirect(url_for('login'))
@app.route('/userlogout')
def userlogout():
    if session.get('user'):
        print(session)
        session.pop('user')
        return redirect(url_for('login'))
    else:
        flash('pls login to logout')
        return redirect(url_for('login'))
@app.route('/forgotpassword',methods=['GET','POST'])
def forgotpassword():
    if request.method=='POST':
        email_id=request.form['email'] #user email #anusha@codegnan.com
        try:
            cursor=mydb.cursor(buffered=True)
            cursor.execute('select count(*) from users where user_email=%s',[email_id])
            count_email=cursor.fetchone()  #(1,) or (0,)
            cursor.close()
        except Exception as e:
            print(e)
            flash('could not take user details')
            return redirect(url_for('login'))
        else:
            if count_email[0]==1:
                subject='Reset link for forgot password '
                body=f"click the link  for {url_for('newpassword',data=endata(email_id),_external=True)}"
                send_mail(to=email_id,subject=subject,body=body)
                flash('Resetlink has been sent to given mail')
                return redirect(url_for('forgotpassword'))
            elif count_email[0]==0:
                flash('email not found pls check')

    return render_template('forgotpassword.html')
@app.route('/newpassword/<data>',methods=['GET','PUT'])
def newpassword(data):
    try:
        email_data=dndata(data)
    except Exception as e:
        print(e)
        flash('could fetch user data ')
        return redirect(url_for('newpassword',data=data))
    else:
        if request.method=='PUT':
            new_password=request.get_json()['password']
            try:
                cursor=mydb.cursor(buffered=True)
                cursor.execute('update users set user_password=%s where user_email=%s',[new_password,email_data])
                mydb.commit()
                cursor.close()
            except Exception as e:
                print(e)
                flash('could not update password')
                return redirect(url_for('newpassword',data=data))
            else:
                return 'ok'
    return render_template('newpassword.html',data=data)
app.run(use_reloader=True,debug=True)