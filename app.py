from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = 'supersecretkey'

# Configuração do banco de dados com caminho absoluto
base_dir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(base_dir, "appointments.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Modelo para armazenar os cadastros de clientes
class Lead(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    contact_number = db.Column(db.String(20), nullable=False)
    email = db.Column(db.String(100), nullable=False)
    income = db.Column(db.String(50), nullable=False)
    work_model = db.Column(db.String(10), nullable=False)   # PJ ou CLT
    has_fgts = db.Column(db.String(10), nullable=False)     # Sim ou Não
    created_at = db.Column(db.String(16), default=lambda: datetime.now().strftime('%d/%m/%Y %H:%M'))

    def __repr__(self):
        return f'Lead({self.name}, {self.income}, {self.work_model}, FGTS: {self.has_fgts})'

WORK_MODELS = ["CLT", "PJ"]
FGTS_OPTIONS = ["Sim", "Não"]

@app.route('/')
def index():
    return render_template('index.html', work_models=WORK_MODELS, fgts_options=FGTS_OPTIONS)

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
    contact_number = request.form['contact_number'].strip()
    email = request.form['email'].strip()
    income = request.form['income'].strip()
    work_model = request.form['work_model']
    has_fgts = request.form['has_fgts']

    if not all([client_name, contact_number, email, income, work_model, has_fgts]):
        flash('Erro: Todos os campos são obrigatórios.')
        return redirect(url_for('index'))

    if work_model not in WORK_MODELS or has_fgts not in FGTS_OPTIONS:
        flash('Erro: Opção selecionada inválida.')
        return redirect(url_for('index'))

    try:
        new_lead = Lead(
            name=client_name,
            contact_number=contact_number,
            email=email,
            income=income,
            work_model=work_model,
            has_fgts=has_fgts
        )
        db.session.add(new_lead)
        db.session.commit()

        flash(f'✅ Obrigado, {client_name}! Seu cadastro foi realizado com sucesso.')
        return redirect(url_for('index'))

    except Exception as e:
        db.session.rollback()
        return f"Erro ao salvar cadastro: {str(e)}", 500

@app.route('/appointments')
def appointments():
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin'))

    all_leads = Lead.query.order_by(Lead.id.desc()).all()
    return render_template('appointments.html', leads=all_leads)

@app.route('/edit/<int:lead_id>', methods=['GET', 'POST'])
def edit(lead_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin'))

    lead = Lead.query.get_or_404(lead_id)

    if request.method == 'POST':
        new_name = request.form['name'].strip()
        new_contact = request.form['contact_number'].strip()
        new_email = request.form['email'].strip()
        new_income = request.form['income'].strip()
        new_work_model = request.form['work_model']
        new_has_fgts = request.form['has_fgts']

        if not all([new_name, new_contact, new_email, new_income, new_work_model, new_has_fgts]):
            flash('Todos os campos são obrigatórios.', 'error')
            return redirect(url_for('edit', lead_id=lead_id))

        try:
            lead.name = new_name
            lead.contact_number = new_contact
            lead.email = new_email
            lead.income = new_income
            lead.work_model = new_work_model
            lead.has_fgts = new_has_fgts

            db.session.commit()
            flash('Cadastro atualizado com sucesso!', 'success')
            return redirect(url_for('appointments'))

        except Exception as e:
            db.session.rollback()
            flash(f'Erro ao atualizar cadastro: {str(e)}', 'error')
            return redirect(url_for('edit', lead_id=lead_id))

    return render_template('edit_appointment.html',
                           lead=lead,
                           work_models=WORK_MODELS,
                           fgts_options=FGTS_OPTIONS)

@app.route('/delete/<int:lead_id>', methods=['POST'])
def delete(lead_id):
    if not session.get('admin_logged_in'):
        return redirect(url_for('admin'))

    lead = Lead.query.get_or_404(lead_id)

    try:
        db.session.delete(lead)
        db.session.commit()
        flash('Cadastro excluído com sucesso!', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Erro ao excluir cadastro: {str(e)}', 'error')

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