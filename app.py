from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import date, timedelta
import os

app = Flask(__name__)
app.secret_key = 'supersecretkey'  # Em produção, use uma chave mais segura

# Configuração do banco de dados com caminho absoluto
base_dir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(base_dir, "appointments.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Modelo para armazenar os agendamentos
class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    date = db.Column(db.String(10), nullable=False)
    time = db.Column(db.String(5), nullable=False)
    property_choice = db.Column(db.String(200), nullable=False)
    contact_number = db.Column(db.String(15), nullable=False)  # Campo para número de contato
    email = db.Column(db.String(100), nullable=False)  # Campo para email

    def __repr__(self):
        return f'Appointment({self.name}, {self.date}, {self.time}, {self.property_choice}, {self.contact_number}, {self.email})'

# Atualização da lista de imóveis
properties = [
    "Praça Santo Antônio - Rua José Guerra, 626",
    "Atmosfera Jaguaré - Av. Jaguaré, 1487",
    "Neo Sacomã - Av. Padre Arlindo, 485",
    "Astro Santa Marina - Av. Ermano Marchetti, 1009",
    "Barra Funda 930 - R. Cônego Vicente Miguel Marino, 134",
    "Next Guarulhos - Avenida Guarulhos, 3459"
]

def get_time_options():
    """Gera opções de horário a cada 30 minutos, entre 08:30 e 19:00"""
    time_options = []
    start_hour = 8
    end_hour = 19
    for h in range(start_hour, end_hour + 1):
        for m in [0, 30]:  # Intervalo de 30 minutos
            time_options.append(f"{h:02d}:{m:02d}")
    return time_options

def get_today():
    """Retorna a data de hoje no formato YYYY-MM-DD"""
    return date.today().isoformat()

def get_tomorrow():
    """Retorna a data de amanhã no formato YYYY-MM-DD"""
    tomorrow = date.today() + timedelta(days=1)
    return tomorrow.isoformat()

@app.route('/')
def index():
    time_options = get_time_options()
    today = get_today()
    return render_template('index.html', 
                         properties=properties, 
                         time_options=time_options, 
                         today=today)

@app.route('/admin', methods=['GET', 'POST'])
def admin():
    if request.method == 'POST':
        password = request.form['password']
        if password == '12345':
            session['admin_logged_in'] = True
            return redirect(url_for('appointments'))
        else:
            flash('Senha incorreta. Tente novamente.', 'error')

    return render_template('admin.html')

@app.route('/submit', methods=['POST'])
def submit():
    client_name = request.form['name'].strip()
    selected_date = request.form['date']
    time = request.form['time']
    property_choice = request.form['property']
    contact_number = request.form['contact_number'].strip()  # Novo campo para número de contato
    email = request.form['email'].strip()  # Novo campo para email

    # Validações básicas
    if not all([client_name, selected_date, time, property_choice, contact_number, email]):
        return "Erro: Todos os campos são obrigatórios.", 400

    today = get_today()
    if selected_date < today:
        return f"Erro: Não é possível agendar visitas em datas passadas. Data mínima: {today}", 400

    existing_appointment = Appointment.query.filter_by(date=selected_date, time=time).first()
    if existing_appointment:
        return f"Erro: Já existe um agendamento para o dia {selected_date} às {time}. Por favor, escolha outro horário.", 400

    if property_choice not in properties:
        return "Erro: Imóvel selecionado não é válido.", 400

    try:
        new_appointment = Appointment(
            name=client_name,
            date=selected_date,
            time=time,
            property_choice=property_choice,
            contact_number=contact_number,  # Inclui o novo campo
            email=email  # Inclui o novo campo
        )
        db.session.add(new_appointment)
        db.session.commit()
        
        return f"✅ Obrigado, {client_name}! Você agendou uma visita para {property_choice} no dia {selected_date} às {time}."

    except Exception as e:
        db.session.rollback()
        return f"Erro ao salvar agendamento: {str(e)}", 500

@app.route('/appointments')
def appointments():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin'))
    
    all_appointments = Appointment.query.order_by(Appointment.date, Appointment.time).all()
    today = get_today()
    tomorrow = get_tomorrow()
    
    return render_template('appointments.html', 
                         appointments=all_appointments,
                         today=today,
                         tomorrow=tomorrow)

@app.route('/edit/<int:appointment_id>', methods=['GET', 'POST'])
def edit(appointment_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin'))
    
    appointment = Appointment.query.get_or_404(appointment_id)

    if request.method == 'POST':
        new_name = request.form['name'].strip()
        new_date = request.form['date']
        new_time = request.form['time']
        new_property = request.form['property']
        new_contact = request.form['contact_number'].strip()  # Novo campo para número de contato
        new_email = request.form['email'].strip()  # Novo campo para email

        if not all([new_name, new_date, new_time, new_property, new_contact, new_email]):
            flash('Todos os campos são obrigatórios.', 'error')
            return redirect(url_for('edit', appointment_id=appointment_id))

        if new_date < get_today():
            flash('Não é possível agendar em datas passadas.', 'error')
            return redirect(url_for('edit', appointment_id=appointment_id))

        if new_property not in properties:
            flash('Imóvel inválido.', 'error')
            return redirect(url_for('edit', appointment_id=appointment_id))

        conflict = Appointment.query.filter(
            Appointment.date == new_date,
            Appointment.time == new_time,
            Appointment.id != appointment_id
        ).first()

        if conflict:
            flash(f'Conflito de horário: Já existe um agendamento para {new_date} às {new_time}.', 'error')
            return redirect(url_for('edit', appointment_id=appointment_id))

        try:
            appointment.name = new_name
            appointment.date = new_date
            appointment.time = new_time
            appointment.property_choice = new_property
            appointment.contact_number = new_contact  # Atualiza o novo campo
            appointment.email = new_email  # Atualiza o novo campo
            
            db.session.commit()
            flash('Agendamento atualizado com sucesso!', 'success')
            return redirect(url_for('appointments'))

        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar agendamento: {str(e)}', 'error')
            return redirect(url_for('edit', appointment_id=appointment_id))

    time_options = get_time_options()
    today = get_today()
    
    return render_template('edit_appointment.html', 
                         appointment=appointment, 
                         properties=properties, 
                         time_options=time_options,
                         today=today)

@app.route('/delete/<int:appointment_id>', methods=['POST'])
def delete(appointment_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin'))
    
    appointment = Appointment.query.get_or_404(appointment_id)
    
    try:
        db.session.delete(appointment)
        db.session.commit()
        flash('Agendamento excluído com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir agendamento: {str(e)}', 'error')
    
    return redirect(url_for('appointments'))

@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    flash('Você foi desconectado.', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, host='0.0.0.0', port=5000)