#!/usr/bin/python
# -*- coding: utf-8 -*- 

from flask import Flask, url_for, session, render_template, Response, request, flash, redirect, abort, jsonify
from flaskext.mysql import MySQL
import json
import time


mysql = MySQL()

app = Flask(__name__)
app.config.from_object(__name__)
app.config.from_envvar('IROOM_SETTINGS', silent=True)
mysql.init_app(app)
last_value = [0,0,0,0,0]

def event_sensor():
	while True:		   
		conn = mysql.connect()
		cursor = conn.cursor()
		cursor.execute ("select valor from sensors where nombre='temperature' order by time desc")
		temperatura = int(cursor.fetchone()[0])
		if temperatura != last_value[0]:
			sensor = {"tipo":"temperatura", "valor":temperatura}
			data_json = json.dumps(sensor)
			print (sensor)
			yield 'data: %s\n\n' % str(data_json)
			last_value[0] = temperatura
			#flash('Actualizado sensor de temperatura')
			 
		
		cursor.execute("select valor from sensors where nombre='humidity' order by time desc")
		humedad = int(cursor.fetchone()[0])
		if humedad != last_value[1]:
			yield 'data: %s\n\n' % str(json.dumps({"tipo":"humedad", "valor":humedad}))
			last_value[1] = humedad

		cursor.execute("select valor from sensors where nombre='light' order by time desc")
		luz = int(cursor.fetchone()[0])
		if luz != last_value[2]:
			yield 'data: %s\n\n' % str(json.dumps({"tipo":"luz", "valor":luz}))
			last_value[2] = luz

		cursor.execute("select valor from sensors where nombre='sound' order by time desc")
		sonido = int(cursor.fetchone()[0])
		if sonido != last_value[3]:
			yield 'data: %s\n\n' % str(json.dumps({"tipo":"sonido", "valor":sonido}))
			last_value[3] = sonido

		cursor.execute("select valor from sensors where nombre='motion' order by time desc")
		movimiento = int(cursor.fetchone()[0])
		if movimiento != last_value[4]:
			yield 'data: %s\n\n' % str(json.dumps({"tipo":"movimiento", "valor":movimiento}))
			last_value[4] = movimiento
		
		conn.close()
		time.sleep(1)

		#lee ultimo valor, mira si cambia, lo envia a la pagina con yield


	   
@app.route('/update_sensor')
def sse_request():	  
	return Response(event_sensor(), mimetype='text/event-stream')
	  
@app.route('/')
def main(): 
	return render_template('index.html')
		
@app.route('/sensors')

def sensors():
	return render_template('sensors.html') #pide devuelve


@app.route('/login', methods=['GET', 'POST'])
def login():
	error = None
	if request.method == 'POST':
		if request.form['username'] != app.config['USERNAME']:
			error = 'Invalid username'
		elif request.form['password'] != app.config['PASSWORD']:
			error = 'Invalid password'
		else:
			session['logged_in'] = True
			flash('Has entrado en la sesion')
			return redirect(url_for('sensors'))
	return render_template('login.html', error=error)


@app.route('/logout')
def logout():
	session.pop('logged_in', None)
	flash('Has salido de la sesion')
	return redirect(url_for('main'))


@app.route('/iluminacion')
def iluminacion():
	return render_template('iluminacion.html')
	

@app.route('/setcolor', methods=['GET'])
def setcolor():
	if not session.get('logged_in'):
		return jsonify(error='No identificado'), 401
	color = request.args.get('color')
	if len(color) != 7 or color[0] != '#':
		return jsonify(error='Color incorrecto'), 400
	try:
		red = int(color[1:3], 16)
		green = int(color[3:5], 16)
		blue = int(color[5:7], 16)
	except ValueError:
		return jsonify(error='Color incorrecto'), 400
	conn = mysql.connect()
	cursor = conn.cursor()
	for nombre, valor in [('red', red), ('green', green), ('blue', blue)]:
		cursor.execute("INSERT INTO sensors(nombre, valor) values(%s, %s)", (nombre, valor))
	conn.commit()
	cursor.close()
	conn.close()
	return jsonify(color=color, red=red, green=green, blue=blue)
	

@app.route('/URL/<codigo>')
def recortador(codigo):
	if not session.get('logged_in'):
		return redirect(url_for('main'))
	conn = mysql.connect() #el conn hace la conexion con la base de datos
	cursor = conn.cursor() #cursor es el que hace la consulta a la base de datos
	cursor.execute ("select url from urls where codigo=%s", (codigo,)) 
	fila = cursor.fetchone()
	conn.close() 
	if fila:
		return redirect(fila[0]) #return a la url que esta en la base de datos
	return redirect(url_for('main'))

if __name__=='__main__':
	with app.test_request_context():
		app.debug = True
		app.run(host ='0.0.0.0')
		
