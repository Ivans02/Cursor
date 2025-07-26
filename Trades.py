import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import calendar
import json
import os
import psycopg2
from psycopg2.extras import RealDictCursor

# Configure page
st.set_page_config(
    page_title="Trading Tracker - Robôs Brasileiros",
    page_icon="📈",
    layout="wide"
)

# Database functions
def get_db_connection():
    """Get database connection"""
    try:
        conn = psycopg2.connect(
            host=os.environ.get('PGHOST'),
            database=os.environ.get('PGDATABASE'),
            user=os.environ.get('PGUSER'),
            password=os.environ.get('PGPASSWORD'),
            port=os.environ.get('PGPORT')
        )
        return conn
    except Exception as e:
        st.error(f"Database connection error: {e}")
        return None

def init_database():
    """Initialize database table"""
    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    CREATE TABLE IF NOT EXISTS trades (
                        id SERIAL PRIMARY KEY,
                        data DATE NOT NULL,
                        tipo VARCHAR(10) NOT NULL,
                        entrada DECIMAL(10,2) NOT NULL,
                        saida DECIMAL(10,2) NOT NULL,
                        pontos DECIMAL(10,2) NOT NULL,
                        valor DECIMAL(10,2) NOT NULL,
                        robo VARCHAR(50) NOT NULL,
                        dia_semana VARCHAR(20) NOT NULL,
                        contratos INTEGER DEFAULT 1,
                        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                    )
                """)
                
                # Add contracts column to existing table if it doesn't exist
                cur.execute("""
                    ALTER TABLE trades 
                    ADD COLUMN IF NOT EXISTS contratos INTEGER DEFAULT 1
                """)
                
                # Update entrada and saida columns to support decimal values
                cur.execute("""
                    ALTER TABLE trades 
                    ALTER COLUMN entrada TYPE DECIMAL(10,2) USING entrada::DECIMAL(10,2)
                """)
                
                cur.execute("""
                    ALTER TABLE trades 
                    ALTER COLUMN saida TYPE DECIMAL(10,2) USING saida::DECIMAL(10,2)
                """)
                conn.commit()
        except Exception as e:
            st.error(f"Database initialization error: {e}")
        finally:
            conn.close()

def save_trade_to_db(trade):
    """Save trade to database"""
    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO trades (data, tipo, entrada, saida, pontos, valor, robo, dia_semana, contratos)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    trade['Data'],
                    trade['Compra ou Venda'],
                    trade['Entrada'],
                    trade['Saída'],
                    trade['Quantidade de Pontos'],
                    trade['Valor'],
                    trade['Robô'],
                    trade['Dia da Semana'],
                    trade.get('Contratos', 1)
                ))
                conn.commit()
        except Exception as e:
            st.error(f"Error saving trade: {e}")
        finally:
            conn.close()

def load_trades_from_db():
    """Load all trades from database"""
    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM trades ORDER BY data DESC, created_at DESC")
                rows = cur.fetchall()
                
                trades = []
                for row in rows:
                    trades.append({
                        'id': row['id'],
                        'Data': row['data'],
                        'Compra ou Venda': row['tipo'],
                        'Entrada': row['entrada'],
                        'Saída': row['saida'],
                        'Quantidade de Pontos': float(row['pontos']),
                        'Valor': float(row['valor']),
                        'Robô': row['robo'],
                        'Dia da Semana': row['dia_semana'],
                        'Contratos': row.get('contratos', 1)
                    })
                return trades
        except Exception as e:
            st.error(f"Error loading trades: {e}")
            return []
        finally:
            conn.close()
    return []

def update_trade_in_db(trade_id, trade):
    """Update trade in database"""
    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE trades 
                    SET data=%s, tipo=%s, entrada=%s, saida=%s, pontos=%s, valor=%s, robo=%s, dia_semana=%s, contratos=%s
                    WHERE id=%s
                """, (
                    trade['Data'],
                    trade['Compra ou Venda'],
                    trade['Entrada'],
                    trade['Saída'],
                    trade['Quantidade de Pontos'],
                    trade['Valor'],
                    trade['Robô'],
                    trade['Dia da Semana'],
                    trade.get('Contratos', 1),
                    trade_id
                ))
                conn.commit()
        except Exception as e:
            st.error(f"Error updating trade: {e}")
        finally:
            conn.close()

def delete_trade_from_db(trade_id):
    """Delete trade from database"""
    conn = get_db_connection()
    if conn:
        try:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM trades WHERE id = %s", (trade_id,))
                conn.commit()
        except Exception as e:
            st.error(f"Error deleting trade: {e}")
        finally:
            conn.close()

# Password protection
def check_password():
    """Returns True if the user had the correct password."""
    
    def password_entered():
        """Checks whether a password entered by the user is correct."""
        if st.session_state["password"] == "trader123":
            st.session_state["password_correct"] = True
            del st.session_state["password"]  # don't store password
        else:
            st.session_state["password_correct"] = False

    if "password_correct" not in st.session_state:
        # First run, show input for password.
        st.text_input(
            "Senha", type="password", on_change=password_entered, key="password"
        )
        st.write("*Digite a senha para acessar o sistema.*")
        return False
    elif not st.session_state["password_correct"]:
        # Password not correct, show input + error.
        st.text_input(
            "Senha", type="password", on_change=password_entered, key="password"
        )
        st.error("😞 Senha incorreta")
        return False
    else:
        # Password correct.
        return True



# Initialize database
init_database()

# Initialize session state for storing trades
if 'trades' not in st.session_state:
    st.session_state.trades = load_trades_from_db()

# Initialize edit mode
if 'edit_mode' not in st.session_state:
    st.session_state.edit_mode = False
if 'edit_index' not in st.session_state:
    st.session_state.edit_index = -1

# Robot configurations with their multipliers
ROBOTS = {
    "Copy Bit": 0.01,
    "Term.": 0.20,
    "Smarttbot": 0.20,
    "Term. S/ XP": 0.20,
    "Radar": 0.40,
    "Term. S/ Credit": 0.20,
    "Gladiador": 0.20
}

def calculate_points(trade_type, entrada, saida):
    """Calculate points based on trade type"""
    if trade_type == "Compra":
        return saida - entrada
    else:  # Venda
        return entrada - saida

def calculate_value(points, selected_robot, contracts=1):
    """Calculate trade value based on selected robot, points, and contracts"""
    if selected_robot in ROBOTS:
        base_value = points * ROBOTS[selected_robot]
        # Only Copy Bit uses contracts multiplier
        if selected_robot == "Copy Bit":
            return base_value * contracts
        else:
            return base_value
    return 0

def save_to_file():
    """Auto-save trades to file"""
    try:
        trades_to_save = []
        for trade in st.session_state.trades:
            trade_copy = trade.copy()
            if hasattr(trade_copy['Data'], 'isoformat'):
                trade_copy['Data'] = trade_copy['Data'].isoformat()
            trades_to_save.append(trade_copy)
        
        with open('trades_backup.json', 'w', encoding='utf-8') as f:
            json.dump(trades_to_save, f, ensure_ascii=False, indent=2)
    except Exception:
        pass  # Silent fail to avoid UI interruption

def load_from_file():
    """Auto-load trades from file"""
    try:
        if os.path.exists('trades_backup.json'):
            with open('trades_backup.json', 'r', encoding='utf-8') as f:
                content = f.read().strip()
                if content:
                    trades_data = json.loads(content)
                    
                    for trade in trades_data:
                        if isinstance(trade['Data'], str):
                            if 'T' in trade['Data']:
                                trade['Data'] = datetime.fromisoformat(trade['Data']).date()
                            else:
                                trade['Data'] = datetime.fromisoformat(trade['Data']).date()
                    
                    return trades_data
        return []
    except Exception:
        return []

def add_trade(data, trade_type, entrada, saida, robot, contracts=1):
    """Add a new trade to the database and session state"""
    points = calculate_points(trade_type, entrada, saida)
    value = calculate_value(points, robot, contracts)
    
    trade = {
        'Data': data,
        'Compra ou Venda': trade_type,
        'Entrada': entrada,
        'Saída': saida,
        'Quantidade de Pontos': points,
        'Valor': value,
        'Robô': robot,
        'Dia da Semana': calendar.day_name[data.weekday()],
        'Contratos': contracts
    }
    
    save_trade_to_db(trade)
    st.session_state.trades = load_trades_from_db()  # Reload from database

def update_trade(index, data, trade_type, entrada, saida, robot, contracts=1):
    """Update an existing trade in the database"""
    points = calculate_points(trade_type, entrada, saida)
    value = calculate_value(points, robot, contracts)
    
    trade = {
        'Data': data,
        'Compra ou Venda': trade_type,
        'Entrada': entrada,
        'Saída': saida,
        'Quantidade de Pontos': points,
        'Valor': value,
        'Robô': robot,
        'Dia da Semana': calendar.day_name[data.weekday()],
        'Contratos': contracts
    }
    
    trade_id = st.session_state.trades[index]['id']
    update_trade_in_db(trade_id, trade)
    st.session_state.trades = load_trades_from_db()  # Reload from database

def delete_trade(index):
    """Delete a trade from the database"""
    if 0 <= index < len(st.session_state.trades):
        trade_id = st.session_state.trades[index]['id']
        delete_trade_from_db(trade_id)
        st.session_state.trades = load_trades_from_db()  # Reload from database

def prepare_data_for_download():
    """Prepare trades data for JSON download"""
    from decimal import Decimal
    trades_to_export = []
    for trade in st.session_state.trades:
        trade_copy = trade.copy()
        # Convert date to string for JSON
        if hasattr(trade_copy['Data'], 'isoformat'):
            trade_copy['Data'] = trade_copy['Data'].isoformat()
        # Convert Decimal values to float for JSON serialization
        for key, value in trade_copy.items():
            if isinstance(value, Decimal):
                trade_copy[key] = float(value)
        trades_to_export.append(trade_copy)
    return json.dumps(trades_to_export, ensure_ascii=False, indent=2)

def load_data_from_upload(uploaded_file):
    """Load trades data from uploaded JSON file"""
    try:
        content = uploaded_file.read().decode('utf-8')
        trades_data = json.loads(content)
        
        # Convert string dates back to date objects
        for trade in trades_data:
            if isinstance(trade['Data'], str):
                if 'T' in trade['Data']:
                    trade['Data'] = datetime.fromisoformat(trade['Data']).date()
                else:
                    trade['Data'] = datetime.fromisoformat(trade['Data']).date()
        
        return trades_data
    except Exception as e:
        st.error(f"Erro ao carregar arquivo: {e}")
        return None

def create_positive_negative_chart():
    """Create chart showing positive vs negative trades"""
    if not st.session_state.trades:
        return None
    
    df = pd.DataFrame(st.session_state.trades)
    positive_trades = len(df[df['Quantidade de Pontos'] > 0])
    negative_trades = len(df[df['Quantidade de Pontos'] < 0])
    zero_trades = len(df[df['Quantidade de Pontos'] == 0])
    
    fig = go.Figure(data=[
        go.Bar(
            x=['Trades Positivos', 'Trades Negativos', 'Trades Zerados'],
            y=[positive_trades, negative_trades, zero_trades],
            marker_color=['green', 'red', 'gray']
        )
    ])
    
    fig.update_layout(
        title="Distribuição de Trades: Positivos vs Negativos",
        xaxis_title="Tipo de Trade",
        yaxis_title="Quantidade",
        showlegend=False
    )
    
    return fig

def create_positive_trades_by_day_chart():
    """Create chart showing positive trades by day of week (weekdays only)"""
    if not st.session_state.trades:
        return None
    
    df = pd.DataFrame(st.session_state.trades)
    positive_df = df[df['Quantidade de Pontos'] > 0]
    
    if positive_df.empty:
        return None
    
    # Count trades by day of week
    day_counts = positive_df['Dia da Semana'].value_counts()
    
    # Only weekdays
    weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    day_counts = day_counts.reindex(weekdays, fill_value=0)
    
    fig = px.bar(
        x=day_counts.index,
        y=day_counts.values,
        title="Trades Positivos por Dia da Semana",
        labels={'x': 'Dia da Semana', 'y': 'Quantidade de Trades Positivos'},
        color=day_counts.values,
        color_continuous_scale='Greens'
    )
    
    return fig

def create_negative_trades_by_day_chart():
    """Create chart showing negative trades by day of week (weekdays only)"""
    if not st.session_state.trades:
        return None
    
    df = pd.DataFrame(st.session_state.trades)
    negative_df = df[df['Quantidade de Pontos'] < 0]
    
    if negative_df.empty:
        return None
    
    day_counts = negative_df['Dia da Semana'].value_counts()
    
    # Only weekdays
    weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    day_counts = day_counts.reindex(weekdays, fill_value=0)
    
    fig = px.bar(
        x=day_counts.index,
        y=day_counts.values,
        title="Trades Negativos por Dia da Semana",
        labels={'x': 'Dia da Semana', 'y': 'Quantidade de Trades Negativos'},
        color=day_counts.values,
        color_continuous_scale='Reds'
    )
    
    return fig

def create_positive_value_by_day_chart():
    """Create chart showing positive values (R$) by day of week"""
    if not st.session_state.trades:
        return None
    
    df = pd.DataFrame(st.session_state.trades)
    positive_df = df[df['Valor'] > 0]
    
    if positive_df.empty:
        return None
    
    # Sum values by day of week
    day_values = positive_df.groupby('Dia da Semana')['Valor'].sum()
    
    # Only weekdays
    weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    day_values = day_values.reindex(weekdays, fill_value=0)
    
    fig = px.bar(
        x=day_values.index,
        y=day_values.values,
        title="Valores Positivos (R$) por Dia da Semana",
        labels={'x': 'Dia da Semana', 'y': 'Valor Total (R$)'},
        color=day_values.values,
        color_continuous_scale='Greens'
    )
    
    return fig

def create_negative_value_by_day_chart():
    """Create chart showing negative values (R$) by day of week"""
    if not st.session_state.trades:
        return None
    
    df = pd.DataFrame(st.session_state.trades)
    negative_df = df[df['Valor'] < 0]
    
    if negative_df.empty:
        return None
    
    # Sum values by day of week (absolute values for display)
    day_values = negative_df.groupby('Dia da Semana')['Valor'].sum().abs()
    
    # Only weekdays
    weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    day_values = day_values.reindex(weekdays, fill_value=0)
    
    fig = px.bar(
        x=day_values.index,
        y=day_values.values,
        title="Valores Negativos (R$) por Dia da Semana",
        labels={'x': 'Dia da Semana', 'y': 'Valor Total (R$)'},
        color=day_values.values,
        color_continuous_scale='Reds'
    )
    
    return fig

def create_best_worst_days_ranking():
    """Create ranking of best and worst days"""
    if not st.session_state.trades:
        return None, None
    
    df = pd.DataFrame(st.session_state.trades)
    
    # Group by day and sum values
    day_performance = df.groupby('Dia da Semana')['Valor'].sum().sort_values(ascending=False)
    
    # Filter weekdays only
    weekdays = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday']
    day_performance = day_performance.reindex(weekdays).dropna()
    
    # Best days (positive values)
    best_days = day_performance[day_performance > 0].head(5)
    
    # Worst days (negative values)
    worst_days = day_performance[day_performance < 0].tail(5)
    
    return best_days, worst_days

def get_analytics_data():
    """Get analytics data from trades"""
    if not st.session_state.trades:
        return None
    
    df = pd.DataFrame(st.session_state.trades)
    df['Data'] = pd.to_datetime(df['Data'])
    
    # Basic statistics
    total_trades = len(df)
    winning_trades = len(df[df['Valor'] > 0])
    losing_trades = len(df[df['Valor'] < 0])
    win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0
    
    total_profit = df['Valor'].sum()
    avg_profit_per_trade = df['Valor'].mean()
    max_profit = df['Valor'].max()
    max_loss = df['Valor'].min()
    
    # Consecutive wins/losses
    df_sorted = df.sort_values('Data')
    consecutive_wins = 0
    consecutive_losses = 0
    current_win_streak = 0
    current_loss_streak = 0
    max_win_streak = 0
    max_loss_streak = 0
    
    for _, trade in df_sorted.iterrows():
        if trade['Valor'] > 0:
            current_win_streak += 1
            current_loss_streak = 0
            max_win_streak = max(max_win_streak, current_win_streak)
        elif trade['Valor'] < 0:
            current_loss_streak += 1
            current_win_streak = 0
            max_loss_streak = max(max_loss_streak, current_loss_streak)
    
    # Calculate drawdown
    df_sorted['Cumulative'] = df_sorted['Valor'].cumsum()
    df_sorted['Peak'] = df_sorted['Cumulative'].cummax()
    df_sorted['Drawdown'] = df_sorted['Cumulative'] - df_sorted['Peak']
    max_drawdown = df_sorted['Drawdown'].min()
    
    return {
        'total_trades': total_trades,
        'winning_trades': winning_trades,
        'losing_trades': losing_trades,
        'win_rate': win_rate,
        'total_profit': total_profit,
        'avg_profit_per_trade': avg_profit_per_trade,
        'max_profit': max_profit,
        'max_loss': max_loss,
        'max_win_streak': max_win_streak,
        'max_loss_streak': max_loss_streak,
        'max_drawdown': max_drawdown,
        'df': df_sorted
    }

# Password protection - check first
if not check_password():
    st.stop()

# Main app
st.title("📈 Trading Tracker - Robôs Brasileiros")
st.markdown("---")

# Sidebar for navigation
st.sidebar.title("🧭 Navegação")
page = st.sidebar.selectbox("Escolha a página", [
    "📊 Dashboard", 
    "➕ Adicionar Trade", 
    "📋 Gerenciar Trades", 
    "📈 Analytics Avançados", 
    "💾 Backup/Restore"
])

if page == "📊 Dashboard":
    # Main Dashboard
    st.header("📊 Dashboard de Trading")
    
    if st.session_state.trades:
        df = pd.DataFrame(st.session_state.trades)
        
        # Create tabs for better organization
        tab1, tab2, tab3 = st.tabs(["📈 Resumo Geral", "🤖 Performance por Robô", "📅 Análise Temporal"])
        
        with tab1:
            # Key Performance Indicators
            st.subheader("🎯 Indicadores Principais")
            
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                total_trades = len(df)
                st.metric("Total de Trades", total_trades)
            
            with col2:
                positive_trades = len(df[df['Valor'] > 0])
                win_rate = (positive_trades / total_trades) * 100 if total_trades > 0 else 0
                st.metric("Taxa de Acerto", f"{win_rate:.1f}%")
            
            with col3:
                total_value = df['Valor'].sum()
                st.metric("P&L Total", f"R$ {total_value:.2f}")
            
            with col4:
                avg_win = df[df['Valor'] > 0]['Valor'].mean() if len(df[df['Valor'] > 0]) > 0 else 0
                st.metric("Lucro Médio", f"R$ {avg_win:.2f}")
            
            with col5:
                profit_factor = abs(df[df['Valor'] > 0]['Valor'].sum() / df[df['Valor'] < 0]['Valor'].sum()) if df[df['Valor'] < 0]['Valor'].sum() != 0 else 0
                st.metric("Fator de Lucro", f"{profit_factor:.2f}")
            
            st.markdown("---")
            
            # Risk Analysis
            st.subheader("⚠️ Análise de Risco")
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                negative_trades = len(df[df['Valor'] < 0])
                st.metric("Trades Negativos", negative_trades)
            
            with col2:
                avg_loss = df[df['Valor'] < 0]['Valor'].mean() if len(df[df['Valor'] < 0]) > 0 else 0
                st.metric("Prejuízo Médio", f"R$ {avg_loss:.2f}")
            
            with col3:
                largest_loss = df['Valor'].min()
                st.metric("Maior Perda", f"R$ {largest_loss:.2f}")
            
            with col4:
                max_drawdown = 0
                running_max = 0
                cumulative_pnl = df['Valor'].cumsum()
                for value in cumulative_pnl:
                    if value > running_max:
                        running_max = value
                    drawdown = (running_max - value) / running_max if running_max > 0 else 0
                    max_drawdown = max(max_drawdown, drawdown)
                st.metric("Drawdown Máximo", f"{max_drawdown * 100:.1f}%")
            
            st.markdown("---")
            
            # Trade Distribution Chart
            st.subheader("📊 Distribuição de Trades")
            pos_neg_chart = create_positive_negative_chart()
            if pos_neg_chart:
                st.plotly_chart(pos_neg_chart, use_container_width=True)
        
        with tab2:
            # Robot Summary
            st.subheader("🤖 Resumo por Robô")
            robot_summary = df.groupby('Robô').agg({
                'Quantidade de Pontos': ['count', 'sum'],
                'Valor': 'sum'
            }).round(2)
            
            robot_summary.columns = ['Trades', 'Pontos Total', 'Valor Total']
            
            # Create a new dataframe with formatted values
            robot_display = pd.DataFrame()
            robot_display['Trades'] = robot_summary['Trades'].values.astype(int)
            robot_display['Pontos Total'] = [f"{x:.2f}" for x in robot_summary['Pontos Total'].values]
            robot_display['Valor Total'] = [f"R$ {x:.2f}" for x in robot_summary['Valor Total'].values]
            robot_display.index = robot_summary.index
            
            st.dataframe(robot_display, use_container_width=True)
            
            st.markdown("---")
            
            # Performance by Robot - Detailed
            st.subheader("📈 Performance Detalhada por Robô")
            
            robot_performance = []
            for robot_name in df['Robô'].unique():
                robot_data = df[df['Robô'] == robot_name]
                
                total_trades = len(robot_data)
                winning_trades = len(robot_data[robot_data['Valor'] > 0])
                losing_trades = len(robot_data[robot_data['Valor'] < 0])
                
                win_rate = (winning_trades / total_trades) * 100 if total_trades > 0 else 0
                avg_win = robot_data[robot_data['Valor'] > 0]['Valor'].mean() if winning_trades > 0 else 0
                avg_loss = robot_data[robot_data['Valor'] < 0]['Valor'].mean() if losing_trades > 0 else 0
                
                total_pnl = robot_data['Valor'].sum()
                
                robot_performance.append({
                    'Robô': robot_name,
                    'Total Trades': total_trades,
                    'Trades Ganhos': winning_trades,
                    'Trades Perdas': losing_trades,
                    'Taxa Acerto': f"{win_rate:.1f}%",
                    'Lucro Médio': f"R$ {avg_win:.2f}",
                    'Prejuízo Médio': f"R$ {avg_loss:.2f}",
                    'PnL Total': f"R$ {total_pnl:.2f}"
                })
            
            if robot_performance:
                performance_df = pd.DataFrame(robot_performance)
                st.dataframe(performance_df, use_container_width=True)
            
            st.markdown("---")
            
            # Top Positive and Negative Values by Robot
            st.subheader("🏆 Melhores e Piores Trades por Robô")
            
            robot_extremes = []
            for robot_name in df['Robô'].unique():
                robot_trades = df[df['Robô'] == robot_name]['Valor']
                if len(robot_trades) > 0:
                    max_positive = robot_trades.max()
                    min_negative = robot_trades.min()
                    robot_extremes.append({
                        'Robô': robot_name,
                        'Melhor Trade': f"R$ {max_positive:.2f}",
                        'Pior Trade': f"R$ {min_negative:.2f}"
                    })
            
            if robot_extremes:
                extremes_df = pd.DataFrame(robot_extremes)
                st.dataframe(extremes_df, use_container_width=True)
        
        with tab3:
            # Monthly Performance Analysis
            st.subheader("📅 Performance Mensal")
            df_monthly = df.copy()
            df_monthly['Data'] = pd.to_datetime(df_monthly['Data'])
            df_monthly['Mês'] = df_monthly['Data'].dt.to_period('M')
            
            monthly_performance = df_monthly.groupby('Mês').agg({
                'Valor': ['count', 'sum', 'mean'],
                'Quantidade de Pontos': 'sum'
            }).round(2)
            
            monthly_performance.columns = ['Trades', 'PnL Total', 'PnL Médio', 'Pontos Total']
            
            # Format monthly display
            monthly_display = pd.DataFrame()
            monthly_display['Mês'] = [str(month) for month in monthly_performance.index]
            monthly_display['Trades'] = monthly_performance['Trades'].values.astype(int)
            monthly_display['PnL Total'] = [f"R$ {x:.2f}" for x in monthly_performance['PnL Total'].values]
            monthly_display['PnL Médio'] = [f"R$ {x:.2f}" for x in monthly_performance['PnL Médio'].values]
            monthly_display['Pontos Total'] = [f"{x:.2f}" for x in monthly_performance['Pontos Total'].values]
            
            if len(monthly_display) > 0:
                st.dataframe(monthly_display, use_container_width=True)
            
            st.markdown("---")
            
            # Weekly Performance Analysis
            st.subheader("📆 Performance por Dia da Semana")
            
            # Translate day names to Portuguese
            day_translation = {
                'Monday': 'Segunda-feira',
                'Tuesday': 'Terça-feira', 
                'Wednesday': 'Quarta-feira',
                'Thursday': 'Quinta-feira',
                'Friday': 'Sexta-feira',
                'Saturday': 'Sábado',
                'Sunday': 'Domingo'
            }
            
            df_weekly = df.copy()
            df_weekly['Dia Traduzido'] = df_weekly['Dia da Semana'].map(day_translation)
            
            weekly_performance = df_weekly.groupby('Dia Traduzido').agg({
                'Valor': ['count', 'sum', 'mean'],
                'Quantidade de Pontos': 'sum'
            }).round(2)
            
            weekly_performance.columns = ['Trades', 'PnL Total', 'PnL Médio', 'Pontos Total']
            
            # Format weekly display
            weekly_display = pd.DataFrame()
            weekly_display['Dia da Semana'] = weekly_performance.index
            weekly_display['Trades'] = weekly_performance['Trades'].values.astype(int)
            weekly_display['PnL Total'] = [f"R$ {x:.2f}" for x in weekly_performance['PnL Total'].values]
            weekly_display['PnL Médio'] = [f"R$ {x:.2f}" for x in weekly_performance['PnL Médio'].values]
            weekly_display['Pontos Total'] = [f"{x:.2f}" for x in weekly_performance['Pontos Total'].values]
            
            if len(weekly_display) > 0:
                st.dataframe(weekly_display, use_container_width=True)
            
            st.markdown("---")
            
            # Charts section
            st.subheader("📊 Gráficos de Performance")
            
            # Charts by day of week - Trade Count
            col1, col2 = st.columns(2)
            
            with col1:
                positive_day_chart = create_positive_trades_by_day_chart()
                if positive_day_chart:
                    st.plotly_chart(positive_day_chart, use_container_width=True)
                else:
                    st.info("Nenhum trade positivo encontrado.")
            
            with col2:
                negative_day_chart = create_negative_trades_by_day_chart()
                if negative_day_chart:
                    st.plotly_chart(negative_day_chart, use_container_width=True)
                else:
                    st.info("Nenhum trade negativo encontrado.")
            
            # Charts by day of week - Value (R$)
            col1, col2 = st.columns(2)
            
            with col1:
                positive_value_chart = create_positive_value_by_day_chart()
                if positive_value_chart:
                    st.plotly_chart(positive_value_chart, use_container_width=True)
                else:
                    st.info("Nenhum valor positivo encontrado.")
            
            with col2:
                negative_value_chart = create_negative_value_by_day_chart()
                if negative_value_chart:
                    st.plotly_chart(negative_value_chart, use_container_width=True)
                else:
                    st.info("Nenhum valor negativo encontrado.")
    
    else:
        st.info("Nenhum trade cadastrado ainda. Adicione seu primeiro trade usando o menu lateral.")

elif page == "➕ Adicionar Trade":
    st.header("➕ Adicionar Novo Trade")
    
    # Robot selection outside form for reactivity
    st.subheader("Selecione o Robô:")
    robot_index = 0
    
    selected_robot = st.selectbox(
        "Robô",
        list(ROBOTS.keys()),
        index=robot_index,
        help="Selecione o robô utilizado no trade",
        key="robot_selector"
    )
    
    # Contracts field outside form (reactive)
    contracts = 1
    if selected_robot == "Copy Bit":
        contracts = st.number_input(
            "Número de Contratos",
            min_value=1,
            max_value=50,
            value=1,
            step=1,
            help="Quantos contratos foram negociados (apenas para Copy Bit)",
            key="contracts_reactive"
        )
        st.info(f"🔢 Usando {contracts} contrato(s) - Valor será multiplicado por {contracts}")
    elif selected_robot == "Copy Dólar":
        contracts = st.number_input(
            "Número de Contratos",
            min_value=1,
            max_value=50,
            value=1,
            step=1,
            help="Quantos contratos foram negociados (apenas para Copy Dólar)",
            key="contracts_reactive_dolar"
        )
        st.info(f"🔢 Usando {contracts} contrato(s) - Valor será multiplicado por {contracts}")
    else:
        st.info("📝 Contratos disponíveis apenas para Copy Bit e Copy Dólar")
    
    with st.form("trade_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            # Date input
            data = st.date_input(
                "Data",
                value=datetime.today(),
                help="Selecione a data do trade"
            )
            
            # Trade type selection
            trade_type = st.selectbox(
                "Compra ou Venda",
                ["Compra", "Venda"],
                help="Selecione o tipo de operação"
            )
            
            # Entry price
            entrada = st.number_input(
                "Entrada",
                min_value=0.00,
                value=0.00,
                step=0.01,
                format="%.2f",
                help="Preço de entrada da operação"
            )
            
            # Exit price
            saida = st.number_input(
                "Saída",
                min_value=0.00,
                value=0.00,
                step=0.01,
                format="%.2f",
                help="Preço de saída da operação"
            )
        
        with col2:
            # Display robot multiplier for selected robot
            st.info(f"Multiplicador do {selected_robot}: R$ {ROBOTS[selected_robot]:.2f} por ponto")
            
            # Show contracts info
            if selected_robot in ["Copy Bit", "Copy Dólar"]:
                st.info(f"🔢 Usando {contracts} contrato(s) - Valor será multiplicado por {contracts}")
            else:
                st.info("📝 Contratos disponíveis apenas para Copy Bit e Copy Dólar")
            
            # Calculate and display preview
            if entrada > 0 and saida > 0:
                preview_points = calculate_points(trade_type, entrada, saida)
                preview_value = calculate_value(preview_points, selected_robot, contracts)
                
                st.subheader("Preview do Cálculo:")
                st.write(f"**Quantidade de Pontos:** {preview_points:.2f}")
                if selected_robot in ["Copy Bit", "Copy Dólar"] and contracts > 1:
                    base_value = calculate_value(preview_points, selected_robot, 1)
                    st.write(f"**Valor por Contrato:** R$ {base_value:.2f}")
                    st.write(f"**Valor Total ({contracts} contratos):** R$ {preview_value:.2f}")
                else:
                    st.write(f"**Valor:** R$ {preview_value:.2f}")
        
        # Submit button
        submitted = st.form_submit_button("➕ Adicionar Trade", use_container_width=True)
        
        if submitted:
            # Validation
            if entrada <= 0 or saida <= 0:
                st.error("Por favor, insira valores válidos para Entrada e Saída (maiores que zero).")
            else:
                add_trade(data, trade_type, entrada, saida, selected_robot, contracts)
                st.success("Trade adicionado com sucesso!")
                st.rerun()

elif page == "📋 Gerenciar Trades":
    st.header("📋 Gerenciar Trades")
    
    if st.session_state.trades:
        df = pd.DataFrame(st.session_state.trades)
        
        # Format the main dataframe for display
        df_display = df.copy()
        df_display['Data'] = pd.to_datetime(df_display['Data']).dt.strftime('%d/%m/%Y')
        df_display['Quantidade de Pontos'] = df_display['Quantidade de Pontos'].apply(lambda x: f"{x:.2f}")
        df_display['Valor'] = df_display['Valor'].apply(lambda x: f"R$ {x:.2f}")
        
        # Trade list with filters
        col1, col2, col3 = st.columns([2, 2, 2])
        with col1:
            robot_options = ["Todos os Robôs"] + list(ROBOTS.keys())
            selected_filter = st.selectbox(
                "Filtrar por Robô:",
                robot_options,
                key="robot_filter",
                help="Selecione um robô para filtrar os trades"
            )
        with col2:
            st.markdown("⬇️ **Ir para o Fim**: Role para baixo")
        with col3:
            st.markdown("⬆️ **Ir para o Topo**: Role para cima")
        
        # Apply filter
        if selected_filter != "Todos os Robôs":
            df_filtered = df_display[df_display['Robô'] == selected_filter].copy()
            filtered_trades = [trade for trade in st.session_state.trades if trade['Robô'] == selected_filter]
        else:
            df_filtered = df_display.copy()
            filtered_trades = st.session_state.trades
        
        st.write(f"**Mostrando {len(df_filtered)} de {len(df_display)} trades**")
        
        # Table headers
        col1, col2, col3, col4, col5, col6, col7, col8, col9 = st.columns([1.2, 0.8, 0.8, 0.8, 1, 1.5, 1.2, 0.8, 0.8])
        col1.write("**Data**")
        col2.write("**Tipo**")
        col3.write("**Entrada**")
        col4.write("**Saída**")
        col5.write("**Pontos**")
        col6.write("**Valor**")
        col7.write("**Robô**")
        col8.write("**Contratos**")
        col9.write("**Ação**")
        st.divider()
        
        # Display trades with edit option
        for i, (index, row) in enumerate(df_filtered.iterrows()):
            with st.container():
                col1, col2, col3, col4, col5, col6, col7, col8, col9 = st.columns([1.2, 0.8, 0.8, 0.8, 1, 1.5, 1.2, 0.8, 0.8])
                
                col1.write(f"**{row['Data']}**")
                col2.write(row['Compra ou Venda'])
                col3.write(f"{int(row['Entrada'])}")
                col4.write(f"{int(row['Saída'])}")
                col5.write(row['Quantidade de Pontos'])
                
                # Find original trade index in unfiltered data
                original_index = next((idx for idx, trade in enumerate(st.session_state.trades) 
                                     if (trade['Data'] == filtered_trades[i]['Data'] and 
                                         trade['Entrada'] == filtered_trades[i]['Entrada'] and
                                         trade['Saída'] == filtered_trades[i]['Saída'] and
                                         trade['Robô'] == filtered_trades[i]['Robô'])), i)
                
                # Enhanced value display for Copy Bit and Copy Dólar with contracts
                original_trade = filtered_trades[i]
                contracts = original_trade.get('Contratos', 1)
                
                if original_trade['Robô'] in ["Copy Bit", "Copy Dólar"] and contracts > 1:
                    base_value = float(original_trade['Valor']) / contracts
                    col6.write(f"R$ {base_value:.2f} x {contracts}")
                    col6.write(f"**= {row['Valor']}**")
                else:
                    col6.write(row['Valor'])
                
                col7.write(row['Robô'])
                
                # Contracts column
                if original_trade['Robô'] in ["Copy Bit", "Copy Dólar"]:
                    col8.write(f"**{contracts}**")
                else:
                    col8.write("-")
                
                if col9.button("✏️", key=f"edit_{original_index}_{i}", help="Editar trade"):
                    st.session_state.edit_mode = True
                    st.session_state.edit_index = original_index
                    st.rerun()
                
                st.divider()
        
        # Bottom summary
        st.markdown("---")
        if selected_filter != "Todos os Robôs":
            st.write(f"**{selected_filter}: {len(df_filtered)} trades | Total geral: {len(df_display)} trades**")
        else:
            st.write(f"**Total: {len(df_display)} trades registrados**")
        st.markdown("💡 **Dica**: Use o filtro por robô para encontrar trades específicos rapidamente")
    
    else:
        st.info("Nenhum trade cadastrado ainda. Adicione seu primeiro trade usando o menu lateral.")

elif page == "📈 Analytics Avançados":
    # Advanced Analytics Tab
    st.header("📊 Analytics Avançados")
    
    # Get analytics data
    analytics = get_analytics_data()
    
    if analytics:
        # Time period filter
        st.subheader("🔍 Filtros de Período")
        col1, col2 = st.columns(2)
        
        with col1:
            min_date = analytics['df']['Data'].min().date()
            max_date = analytics['df']['Data'].max().date()
            start_date = st.date_input("Data Inicial", value=min_date, min_value=min_date, max_value=max_date)
        
        with col2:
            end_date = st.date_input("Data Final", value=max_date, min_value=min_date, max_value=max_date)
        
        # Filter data
        mask = (analytics['df']['Data'].dt.date >= start_date) & (analytics['df']['Data'].dt.date <= end_date)
        filtered_df = analytics['df'][mask]
        
        if not filtered_df.empty:
            # Filtered analytics
            st.subheader("📈 Estatísticas do Período")
            
            period_trades = len(filtered_df)
            period_wins = len(filtered_df[filtered_df['Valor'] > 0])
            period_losses = len(filtered_df[filtered_df['Valor'] < 0])
            period_win_rate = (period_wins / period_trades) * 100 if period_trades > 0 else 0
            period_profit = filtered_df['Valor'].sum()
            
            col1, col2, col3, col4, col5 = st.columns(5)
            
            with col1:
                st.metric("Trades", period_trades)
            
            with col2:
                st.metric("Ganhos", period_wins)
            
            with col3:
                st.metric("Perdas", period_losses)
            
            with col4:
                st.metric("Taxa de Acerto", f"{period_win_rate:.1f}%")
            
            with col5:
                st.metric("Lucro Total", f"R$ {period_profit:.2f}")
            
            st.markdown("---")
            
            # Daily performance
            st.subheader("📅 Performance Diária")
            daily_perf = filtered_df.groupby(filtered_df['Data'].dt.date)['Valor'].sum().reset_index()
            daily_perf.columns = ['Data', 'Lucro']
            
            fig_daily = px.bar(
                daily_perf, 
                x='Data', 
                y='Lucro',
                title='Lucro Diário',
                color='Lucro',
                color_continuous_scale='RdYlGn'
            )
            fig_daily.update_layout(showlegend=False)
            st.plotly_chart(fig_daily, use_container_width=True)
            
            # Monthly performance
            st.subheader("🗓️ Performance Mensal")
            filtered_df_monthly = filtered_df.copy()
            filtered_df_monthly['Month'] = filtered_df_monthly['Data'].dt.to_period('M')
            monthly_perf = filtered_df_monthly.groupby('Month')['Valor'].sum().reset_index()
            monthly_perf['Month'] = monthly_perf['Month'].astype(str)
            
            fig_monthly = px.bar(
                monthly_perf, 
                x='Month', 
                y='Valor',
                title='Lucro Mensal',
                color='Valor',
                color_continuous_scale='RdYlGn'
            )
            fig_monthly.update_layout(showlegend=False)
            st.plotly_chart(fig_monthly, use_container_width=True)
            
            # Weekday performance
            st.subheader("📊 Performance por Dia da Semana")
            weekday_perf = filtered_df.groupby('Dia da Semana')['Valor'].agg(['sum', 'count', 'mean']).reset_index()
            weekday_perf.columns = ['Dia da Semana', 'Lucro Total', 'Trades', 'Lucro Médio']
            
            fig_weekday = px.bar(
                weekday_perf, 
                x='Dia da Semana', 
                y='Lucro Total',
                title='Lucro Total por Dia da Semana',
                color='Lucro Total',
                color_continuous_scale='RdYlGn'
            )
            fig_weekday.update_layout(showlegend=False)
            st.plotly_chart(fig_weekday, use_container_width=True)
            
            st.markdown("---")
            
            # Risk metrics
            st.subheader("⚠️ Métricas de Risco")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Profit factor
                gross_profit = filtered_df[filtered_df['Valor'] > 0]['Valor'].sum()
                gross_loss = abs(filtered_df[filtered_df['Valor'] < 0]['Valor'].sum())
                profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
                
                st.metric("Profit Factor", f"{profit_factor:.2f}")
                st.metric("Lucro Bruto", f"R$ {gross_profit:.2f}")
                st.metric("Perda Bruta", f"R$ {gross_loss:.2f}")
            
            with col2:
                # Sharpe ratio (simplified)
                if filtered_df['Valor'].std() > 0:
                    sharpe_ratio = filtered_df['Valor'].mean() / filtered_df['Valor'].std()
                else:
                    sharpe_ratio = 0
                
                st.metric("Sharpe Ratio", f"{sharpe_ratio:.2f}")
                st.metric("Volatilidade", f"R$ {filtered_df['Valor'].std():.2f}")
                st.metric("Lucro Médio", f"R$ {filtered_df['Valor'].mean():.2f}")
            
            st.markdown("---")
            
            # Best and worst trades
            st.subheader("🏆 Melhores e Piores Trades")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.write("**🥇 Top 5 Melhores Trades:**")
                best_trades = filtered_df.nlargest(5, 'Valor')[['Data', 'Valor', 'Contratos']]
                best_trades['Data'] = best_trades['Data'].dt.strftime('%d/%m/%Y')
                best_trades['Valor'] = best_trades['Valor'].apply(lambda x: f"R$ {x:.2f}")
                st.dataframe(best_trades, use_container_width=True)
            
            with col2:
                st.write("**📉 Top 5 Piores Trades:**")
                worst_trades = filtered_df.nsmallest(5, 'Valor')[['Data', 'Valor', 'Contratos']]
                worst_trades['Data'] = worst_trades['Data'].dt.strftime('%d/%m/%Y')
                worst_trades['Valor'] = worst_trades['Valor'].apply(lambda x: f"R$ {x:.2f}")
                st.dataframe(worst_trades, use_container_width=True)
            
            st.markdown("---")
            
            # Trading patterns
            st.subheader("🔍 Padrões de Trading")
            
            # Compra vs Venda analysis
            trade_type_analysis = filtered_df.groupby('Compra ou Venda')['Valor'].agg(['sum', 'count', 'mean']).reset_index()
            trade_type_analysis.columns = ['Tipo', 'Lucro Total', 'Trades', 'Lucro Médio']
            
            fig_trade_type = px.bar(
                trade_type_analysis,
                x='Tipo',
                y='Lucro Total',
                title='Performance por Tipo de Trade (Compra vs Venda)',
                color='Lucro Total',
                color_continuous_scale='RdYlGn'
            )
            fig_trade_type.update_layout(showlegend=False)
            st.plotly_chart(fig_trade_type, use_container_width=True)
            
            # Contract analysis (if relevant)
            if filtered_df['Contratos'].max() > 1:
                st.subheader("📊 Análise por Contratos")
                contract_analysis = filtered_df.groupby('Contratos')['Valor'].agg(['sum', 'count', 'mean']).reset_index()
                contract_analysis.columns = ['Contratos', 'Lucro Total', 'Trades', 'Lucro Médio']
                
                fig_contracts = px.scatter(
                    contract_analysis,
                    x='Contratos',
                    y='Lucro Total',
                    size='Trades',
                    title='Análise de Performance por Número de Contratos',
                    hover_data=['Lucro Médio']
                )
                st.plotly_chart(fig_contracts, use_container_width=True)
            
            # Equity curve with drawdown - NEW FEATURE
            st.subheader("📈 Curva de Equity e Drawdown")
            
            # Calculate running statistics
            filtered_df_sorted = filtered_df.sort_values('Data')
            filtered_df_sorted['Equity'] = filtered_df_sorted['Valor'].cumsum()
            filtered_df_sorted['Peak'] = filtered_df_sorted['Equity'].cummax()
            filtered_df_sorted['Drawdown'] = filtered_df_sorted['Equity'] - filtered_df_sorted['Peak']
            
            # Create equity curve with peaks
            fig_equity = go.Figure()
            
            # Equity curve
            fig_equity.add_trace(go.Scatter(
                x=filtered_df_sorted['Data'],
                y=filtered_df_sorted['Equity'],
                mode='lines',
                name='Equity',
                line=dict(color='blue', width=2)
            ))
            
            # Peak line
            fig_equity.add_trace(go.Scatter(
                x=filtered_df_sorted['Data'],
                y=filtered_df_sorted['Peak'],
                mode='lines',
                name='Peak',
                line=dict(color='green', width=1, dash='dash')
            ))
            
            fig_equity.update_layout(
                title='Curva de Equity com Picos',
                xaxis_title='Data',
                yaxis_title='Valor (R$)',
                hovermode='x unified'
            )
            st.plotly_chart(fig_equity, use_container_width=True)
            
            # Drawdown chart
            fig_drawdown = px.area(
                filtered_df_sorted,
                x='Data',
                y='Drawdown',
                title='Drawdown ao Longo do Tempo',
                color_discrete_sequence=['red']
            )
            fig_drawdown.update_layout(
                xaxis_title='Data',
                yaxis_title='Drawdown (R$)'
            )
            st.plotly_chart(fig_drawdown, use_container_width=True)
            
            # Cumulative profit chart
            st.subheader("📈 Evolução do Lucro Acumulado")
            cumulative_profit = filtered_df['Valor'].cumsum()
            fig_cumulative = go.Figure()
            fig_cumulative.add_trace(go.Scatter(
                x=filtered_df['Data'],
                y=cumulative_profit,
                mode='lines',
                name='Lucro Acumulado',
                line=dict(color='blue', width=2)
            ))
            fig_cumulative.update_layout(
                title='Lucro Acumulado ao Longo do Tempo',
                xaxis_title='Data',
                yaxis_title='Lucro Acumulado (R$)',
                hovermode='x'
            )
            st.plotly_chart(fig_cumulative, use_container_width=True)
            
            # Distribution of profits/losses
            st.subheader("📊 Distribuição de Lucros/Perdas")
            fig_hist = px.histogram(
                filtered_df, 
                x='Valor', 
                nbins=20,
                title='Distribuição de Lucros/Perdas',
                labels={'Valor': 'Lucro/Perda (R$)', 'count': 'Frequência'}
            )
            fig_hist.update_layout(showlegend=False)
            st.plotly_chart(fig_hist, use_container_width=True)
            
            # Performance summary table
            st.subheader("📋 Resumo de Performance")
            
            summary_data = {
                'Métrica': [
                    'Total de Trades',
                    'Trades Vencedores',
                    'Trades Perdedores',
                    'Taxa de Acerto (%)',
                    'Lucro Total (R$)',
                    'Lucro Médio por Trade (R$)',
                    'Maior Lucro (R$)',
                    'Maior Perda (R$)',
                    'Profit Factor',
                    'Sharpe Ratio',
                    'Drawdown Máximo (R$)',
                    'Volatilidade (R$)'
                ],
                'Valor': [
                    f"{period_trades:,}",
                    f"{period_wins:,}",
                    f"{period_losses:,}",
                    f"{period_win_rate:.2f}%",
                    f"{period_profit:.2f}",
                    f"{filtered_df['Valor'].mean():.2f}",
                    f"{filtered_df['Valor'].max():.2f}",
                    f"{filtered_df['Valor'].min():.2f}",
                    f"{profit_factor:.2f}",
                    f"{sharpe_ratio:.2f}",
                    f"{filtered_df_sorted['Drawdown'].min():.2f}",
                    f"{filtered_df['Valor'].std():.2f}"
                ]
            }
            
            summary_df = pd.DataFrame(summary_data)
            st.dataframe(summary_df, use_container_width=True, hide_index=True)
            
        else:
            st.warning("Nenhum trade encontrado no período selecionado.")
    else:
        st.info("Nenhum trade encontrado. Adicione alguns trades para ver a análise avançada.")

elif page == "💾 Backup/Restore":
    st.header("💾 Gerenciar Dados")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        # Download data as JSON
        if st.session_state.trades:
            json_data = prepare_data_for_download()
            st.download_button(
                label="📥 Baixar Dados (JSON)",
                data=json_data,
                file_name=f"trades_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json",
                help="Baixar todas as transações em formato JSON",
                key="download_json_backup"
            )
        else:
            st.info("Adicione trades para baixar dados")
    
    with col2:
        # Upload JSON via text input
        st.write("📤 **Carregar Dados (JSON)**")
        
        # Text area for JSON input
        json_input = st.text_area(
            "Cole o conteúdo do arquivo JSON aqui:",
            height=100,
            help="Cole o conteúdo completo do arquivo JSON exportado anteriormente",
            key="json_upload_textarea"
        )
        
        if st.button("Carregar JSON", type="primary", key="load_json_button"):
            if json_input.strip():
                try:
                    trades_data = json.loads(json_input)
                    
                    # Clear existing database data first
                    conn = get_db_connection()
                    if conn:
                        with conn.cursor() as cur:
                            cur.execute("DELETE FROM trades")
                            conn.commit()
                        conn.close()
                    
                    # Insert each trade into database
                    for trade_data in trades_data:
                        # Convert string dates back to date objects
                        if isinstance(trade_data['Data'], str):
                            if 'T' in trade_data['Data']:
                                trade_data['Data'] = datetime.fromisoformat(trade_data['Data']).date()
                            else:
                                trade_data['Data'] = datetime.fromisoformat(trade_data['Data']).date()
                        
                        # Save to database
                        save_trade_to_db(trade_data)
                    
                    # Reload session state from database
                    st.session_state.trades = load_trades_from_db()
                    st.success(f"Carregados {len(trades_data)} trades com sucesso!")
                    st.rerun()
                except json.JSONDecodeError:
                    st.error("Formato JSON inválido. Verifique o conteúdo e tente novamente.")
                except Exception as e:
                    st.error(f"Erro ao carregar dados: {e}")
            else:
                st.warning("Cole o conteúdo JSON antes de carregar.")
    
    with col3:
        # Clear all data
        if st.button("🗑️ Limpar Todos os Dados", type="secondary", key="clear_all_data_button"):
            conn = get_db_connection()
            if conn:
                try:
                    with conn.cursor() as cur:
                        cur.execute("DELETE FROM trades")
                        conn.commit()
                    st.session_state.trades = []
                    st.success("Todos os dados foram removidos!")
                except Exception as e:
                    st.error(f"Erro ao limpar dados: {e}")
                finally:
                    conn.close()
            st.rerun()

# Initialize database and load trades
init_database()
if not st.session_state.trades:
    st.session_state.trades = load_trades_from_db()

# Edit Trade Modal (appears when edit mode is active)
if st.session_state.edit_mode:
    st.markdown("---")
    st.header("✏️ Editar Trade")
    edit_trade = st.session_state.trades[st.session_state.edit_index]
    
    # Robot selection for editing
    robot_index = 0
    try:
        robot_index = list(ROBOTS.keys()).index(edit_trade['Robô'])
    except ValueError:
        robot_index = 0
    
    selected_robot = st.selectbox(
        "Robô",
        list(ROBOTS.keys()),
        index=robot_index,
        help="Selecione o robô utilizado no trade",
        key="edit_robot_selector"
    )
    
    # Contracts field for editing
    contracts = 1
    if selected_robot in ["Copy Bit", "Copy Dólar"]:
        contracts = st.number_input(
            "Número de Contratos",
            min_value=1,
            max_value=50,
            value=int(edit_trade.get('Contratos', 1)),
            step=1,
            help=f"Quantos contratos foram negociados (apenas para {selected_robot})",
            key="edit_contracts"
        )
        st.info(f"🔢 Usando {contracts} contrato(s) - Valor será multiplicado por {contracts}")
    else:
        st.info("📝 Contratos disponíveis apenas para Copy Bit e Copy Dólar")
    
    with st.form("edit_trade_form"):
        col1, col2 = st.columns(2)
        
        with col1:
            # Date input
            data = st.date_input(
                "Data",
                value=edit_trade['Data'],
                help="Selecione a data do trade"
            )
            
            # Trade type selection
            trade_type = st.selectbox(
                "Compra ou Venda",
                ["Compra", "Venda"],
                index=0 if edit_trade['Compra ou Venda'] == "Compra" else 1,
                help="Selecione o tipo de operação"
            )
            
            # Entry price
            entrada = st.number_input(
                "Entrada",
                min_value=0.00,
                value=float(edit_trade['Entrada']),
                step=0.01,
                format="%.2f",
                help="Preço de entrada da operação"
            )
            
            # Exit price
            saida = st.number_input(
                "Saída",
                min_value=0.00,
                value=float(edit_trade['Saída']),
                step=0.01,
                format="%.2f",
                help="Preço de saída da operação"
            )
        
        with col2:
            # Display robot multiplier for selected robot
            st.info(f"Multiplicador do {selected_robot}: R$ {ROBOTS[selected_robot]:.2f} por ponto")
            
            # Show contracts info
            if selected_robot in ["Copy Bit", "Copy Dólar"]:
                st.info(f"🔢 Usando {contracts} contrato(s) - Valor será multiplicado por {contracts}")
            else:
                st.info("📝 Contratos disponíveis apenas para Copy Bit e Copy Dólar")
            
            # Calculate and display preview
            if entrada > 0 and saida > 0:
                preview_points = calculate_points(trade_type, entrada, saida)
                preview_value = calculate_value(preview_points, selected_robot, contracts)
                
                st.subheader("Preview do Cálculo:")
                st.write(f"**Quantidade de Pontos:** {preview_points:.2f}")
                if selected_robot in ["Copy Bit", "Copy Dólar"] and contracts > 1:
                    base_value = calculate_value(preview_points, selected_robot, 1)
                    st.write(f"**Valor por Contrato:** R$ {base_value:.2f}")
                    st.write(f"**Valor Total ({contracts} contratos):** R$ {preview_value:.2f}")
                else:
                    st.write(f"**Valor:** R$ {preview_value:.2f}")
        
        # Submit buttons
        col1, col2, col3 = st.columns(3)
        
        with col1:
            submitted = st.form_submit_button("💾 Salvar Alterações", use_container_width=True)
        
        with col2:
            cancel_edit = st.form_submit_button("❌ Cancelar", use_container_width=True)
        
        with col3:
            delete_current = st.form_submit_button("🗑️ Deletar", use_container_width=True, type="secondary")
        
        if submitted:
            # Validation
            if entrada <= 0 or saida <= 0:
                st.error("Por favor, insira valores válidos para Entrada e Saída (maiores que zero).")
            else:
                update_trade(st.session_state.edit_index, data, trade_type, entrada, saida, selected_robot, contracts)
                st.success("Trade atualizado com sucesso!")
                st.session_state.edit_mode = False
                st.session_state.edit_index = -1
                st.rerun()
        
        if cancel_edit:
            st.session_state.edit_mode = False
            st.session_state.edit_index = -1
            st.rerun()
        
        if delete_current:
            delete_trade(st.session_state.edit_index)
            st.success("Trade deletado com sucesso!")
            st.session_state.edit_mode = False
            st.session_state.edit_index = -1
            st.rerun()
    
    with tab3:
        # Monthly Performance Analysis
        st.subheader("📅 Performance Mensal")
        df_monthly = df.copy()
        df_monthly['Data'] = pd.to_datetime(df_monthly['Data'])
        df_monthly['Mês'] = df_monthly['Data'].dt.to_period('M')
        
        monthly_performance = df_monthly.groupby('Mês').agg({
            'Valor': ['count', 'sum', 'mean'],
            'Quantidade de Pontos': 'sum'
        }).round(2)
        
        monthly_performance.columns = ['Trades', 'PnL Total', 'PnL Médio', 'Pontos Total']
        
        # Format monthly display
        monthly_display = pd.DataFrame()
        monthly_display['Mês'] = [str(month) for month in monthly_performance.index]
        monthly_display['Trades'] = monthly_performance['Trades'].values.astype(int)
        monthly_display['PnL Total'] = [f"R$ {x:.2f}" for x in monthly_performance['PnL Total'].values]
        monthly_display['PnL Médio'] = [f"R$ {x:.2f}" for x in monthly_performance['PnL Médio'].values]
        monthly_display['Pontos Total'] = [f"{x:.2f}" for x in monthly_performance['Pontos Total'].values]
        
        if len(monthly_display) > 0:
            st.dataframe(monthly_display, use_container_width=True)
        
        st.markdown("---")
        
        # Weekly Performance Analysis
        st.subheader("📆 Performance por Dia da Semana")
        
        # Translate day names to Portuguese
        day_translation = {
            'Monday': 'Segunda-feira',
            'Tuesday': 'Terça-feira', 
            'Wednesday': 'Quarta-feira',
            'Thursday': 'Quinta-feira',
            'Friday': 'Sexta-feira',
            'Saturday': 'Sábado',
            'Sunday': 'Domingo'
        }
        
        df_weekly = df.copy()
        df_weekly['Dia Traduzido'] = df_weekly['Dia da Semana'].map(day_translation)
        
        weekly_performance = df_weekly.groupby('Dia Traduzido').agg({
            'Valor': ['count', 'sum', 'mean'],
            'Quantidade de Pontos': 'sum'
        }).round(2)
        
        weekly_performance.columns = ['Trades', 'PnL Total', 'PnL Médio', 'Pontos Total']
        
        # Format weekly display
        weekly_display = pd.DataFrame()
        weekly_display['Dia da Semana'] = weekly_performance.index
        weekly_display['Trades'] = weekly_performance['Trades'].values.astype(int)
        weekly_display['PnL Total'] = [f"R$ {x:.2f}" for x in weekly_performance['PnL Total'].values]
        weekly_display['PnL Médio'] = [f"R$ {x:.2f}" for x in weekly_performance['PnL Médio'].values]
        weekly_display['Pontos Total'] = [f"{x:.2f}" for x in weekly_performance['Pontos Total'].values]
        
        if len(weekly_display) > 0:
            st.dataframe(weekly_display, use_container_width=True)
        
        st.markdown("---")
        
        # Charts section
        st.subheader("📊 Gráficos de Performance")
        
        # Charts by day of week - Trade Count
        col1, col2 = st.columns(2)
        
        with col1:
            positive_day_chart = create_positive_trades_by_day_chart()
            if positive_day_chart:
                st.plotly_chart(positive_day_chart, use_container_width=True)
            else:
                st.info("Nenhum trade positivo encontrado.")
        
        with col2:
            negative_day_chart = create_negative_trades_by_day_chart()
            if negative_day_chart:
                st.plotly_chart(negative_day_chart, use_container_width=True)
            else:
                st.info("Nenhum trade negativo encontrado.")
        
        # Charts by day of week - Value (R$)
        col1, col2 = st.columns(2)
        
        with col1:
            positive_value_chart = create_positive_value_by_day_chart()
            if positive_value_chart:
                st.plotly_chart(positive_value_chart, use_container_width=True)
            else:
                st.info("Nenhum valor positivo encontrado.")
        
        with col2:
            negative_value_chart = create_negative_value_by_day_chart()
            if negative_value_chart:
                st.plotly_chart(negative_value_chart, use_container_width=True)
            else:
                st.info("Nenhum valor negativo encontrado.")
    
    with tab4:
        # Advanced Analytics Tab
        st.subheader("📊 Analytics Avançados")
        
        # Get analytics data
        analytics = get_analytics_data()
        
        if analytics:
            # Time period filter
            st.subheader("🔍 Filtros de Período")
            col1, col2 = st.columns(2)
            
            with col1:
                min_date = analytics['df']['Data'].min().date()
                max_date = analytics['df']['Data'].max().date()
                start_date = st.date_input("Data Inicial", value=min_date, min_value=min_date, max_value=max_date)
            
            with col2:
                end_date = st.date_input("Data Final", value=max_date, min_value=min_date, max_value=max_date)
            
            # Filter data
            mask = (analytics['df']['Data'].dt.date >= start_date) & (analytics['df']['Data'].dt.date <= end_date)
            filtered_df = analytics['df'][mask]
            
            if not filtered_df.empty:
                # Filtered analytics
                st.subheader("📈 Estatísticas do Período")
                
                period_trades = len(filtered_df)
                period_wins = len(filtered_df[filtered_df['Valor'] > 0])
                period_losses = len(filtered_df[filtered_df['Valor'] < 0])
                period_win_rate = (period_wins / period_trades) * 100 if period_trades > 0 else 0
                period_profit = filtered_df['Valor'].sum()
                
                col1, col2, col3, col4, col5 = st.columns(5)
                
                with col1:
                    st.metric("Trades", period_trades)
                
                with col2:
                    st.metric("Ganhos", period_wins)
                
                with col3:
                    st.metric("Perdas", period_losses)
                
                with col4:
                    st.metric("Taxa de Acerto", f"{period_win_rate:.1f}%")
                
                with col5:
                    st.metric("Lucro Total", f"R$ {period_profit:.2f}")
                
                st.markdown("---")
                
                # Daily performance
                st.subheader("📅 Performance Diária")
                daily_perf = filtered_df.groupby(filtered_df['Data'].dt.date)['Valor'].sum().reset_index()
                daily_perf.columns = ['Data', 'Lucro']
                
                fig_daily = px.bar(
                    daily_perf, 
                    x='Data', 
                    y='Lucro',
                    title='Lucro Diário',
                    color='Lucro',
                    color_continuous_scale='RdYlGn'
                )
                fig_daily.update_layout(showlegend=False)
                st.plotly_chart(fig_daily, use_container_width=True)
                
                # Monthly performance
                st.subheader("🗓️ Performance Mensal")
                filtered_df_monthly = filtered_df.copy()
                filtered_df_monthly['Month'] = filtered_df_monthly['Data'].dt.to_period('M')
                monthly_perf = filtered_df_monthly.groupby('Month')['Valor'].sum().reset_index()
                monthly_perf['Month'] = monthly_perf['Month'].astype(str)
                
                fig_monthly = px.bar(
                    monthly_perf, 
                    x='Month', 
                    y='Valor',
                    title='Lucro Mensal',
                    color='Valor',
                    color_continuous_scale='RdYlGn'
                )
                fig_monthly.update_layout(showlegend=False)
                st.plotly_chart(fig_monthly, use_container_width=True)
                
                # Weekday performance
                st.subheader("📊 Performance por Dia da Semana")
                weekday_perf = filtered_df.groupby('Dia da Semana')['Valor'].agg(['sum', 'count', 'mean']).reset_index()
                weekday_perf.columns = ['Dia da Semana', 'Lucro Total', 'Trades', 'Lucro Médio']
                
                fig_weekday = px.bar(
                    weekday_perf, 
                    x='Dia da Semana', 
                    y='Lucro Total',
                    title='Lucro Total por Dia da Semana',
                    color='Lucro Total',
                    color_continuous_scale='RdYlGn'
                )
                fig_weekday.update_layout(showlegend=False)
                st.plotly_chart(fig_weekday, use_container_width=True)
                
                st.markdown("---")
                
                # Risk metrics
                st.subheader("⚠️ Métricas de Risco")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    # Profit factor
                    gross_profit = filtered_df[filtered_df['Valor'] > 0]['Valor'].sum()
                    gross_loss = abs(filtered_df[filtered_df['Valor'] < 0]['Valor'].sum())
                    profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
                    
                    st.metric("Profit Factor", f"{profit_factor:.2f}")
                    st.metric("Lucro Bruto", f"R$ {gross_profit:.2f}")
                    st.metric("Perda Bruta", f"R$ {gross_loss:.2f}")
                
                with col2:
                    # Sharpe ratio (simplified)
                    if filtered_df['Valor'].std() > 0:
                        sharpe_ratio = filtered_df['Valor'].mean() / filtered_df['Valor'].std()
                    else:
                        sharpe_ratio = 0
                    
                    st.metric("Sharpe Ratio", f"{sharpe_ratio:.2f}")
                    st.metric("Volatilidade", f"R$ {filtered_df['Valor'].std():.2f}")
                    st.metric("Lucro Médio", f"R$ {filtered_df['Valor'].mean():.2f}")
                
                st.markdown("---")
                
                # Best and worst trades
                st.subheader("🏆 Melhores e Piores Trades")
                
                col1, col2 = st.columns(2)
                
                with col1:
                    st.write("**🥇 Top 5 Melhores Trades:**")
                    best_trades = filtered_df.nlargest(5, 'Valor')[['Data', 'Valor', 'Contratos']]
                    best_trades['Data'] = best_trades['Data'].dt.strftime('%d/%m/%Y')
                    best_trades['Valor'] = best_trades['Valor'].apply(lambda x: f"R$ {x:.2f}")
                    st.dataframe(best_trades, use_container_width=True)
                
                with col2:
                    st.write("**📉 Top 5 Piores Trades:**")
                    worst_trades = filtered_df.nsmallest(5, 'Valor')[['Data', 'Valor', 'Contratos']]
                    worst_trades['Data'] = worst_trades['Data'].dt.strftime('%d/%m/%Y')
                    worst_trades['Valor'] = worst_trades['Valor'].apply(lambda x: f"R$ {x:.2f}")
                    st.dataframe(worst_trades, use_container_width=True)
                
                st.markdown("---")
                
                # Trading patterns
                st.subheader("🔍 Padrões de Trading")
                
                # Compra vs Venda analysis
                trade_type_analysis = filtered_df.groupby('Compra ou Venda')['Valor'].agg(['sum', 'count', 'mean']).reset_index()
                trade_type_analysis.columns = ['Tipo', 'Lucro Total', 'Trades', 'Lucro Médio']
                
                fig_trade_type = px.bar(
                    trade_type_analysis,
                    x='Tipo',
                    y='Lucro Total',
                    title='Performance por Tipo de Trade (Compra vs Venda)',
                    color='Lucro Total',
                    color_continuous_scale='RdYlGn'
                )
                fig_trade_type.update_layout(showlegend=False)
                st.plotly_chart(fig_trade_type, use_container_width=True)
                
                # Contract analysis (if relevant)
                if filtered_df['Contratos'].max() > 1:
                    st.subheader("📊 Análise por Contratos")
                    contract_analysis = filtered_df.groupby('Contratos')['Valor'].agg(['sum', 'count', 'mean']).reset_index()
                    contract_analysis.columns = ['Contratos', 'Lucro Total', 'Trades', 'Lucro Médio']
                    
                    fig_contracts = px.scatter(
                        contract_analysis,
                        x='Contratos',
                        y='Lucro Total',
                        size='Trades',
                        title='Análise de Performance por Número de Contratos',
                        hover_data=['Lucro Médio']
                    )
                    st.plotly_chart(fig_contracts, use_container_width=True)
                
                # Cumulative profit chart
                st.subheader("📈 Evolução do Lucro Acumulado")
                cumulative_profit = filtered_df['Valor'].cumsum()
                fig_cumulative = go.Figure()
                fig_cumulative.add_trace(go.Scatter(
                    x=filtered_df['Data'],
                    y=cumulative_profit,
                    mode='lines',
                    name='Lucro Acumulado',
                    line=dict(color='blue', width=2)
                ))
                fig_cumulative.update_layout(
                    title='Lucro Acumulado ao Longo do Tempo',
                    xaxis_title='Data',
                    yaxis_title='Lucro Acumulado (R$)',
                    hovermode='x'
                )
                st.plotly_chart(fig_cumulative, use_container_width=True)
                
                # Distribution of profits/losses
                st.subheader("📊 Distribuição de Lucros/Perdas")
                fig_hist = px.histogram(
                    filtered_df, 
                    x='Valor', 
                    nbins=20,
                    title='Distribuição de Lucros/Perdas',
                    labels={'Valor': 'Lucro/Perda (R$)', 'count': 'Frequência'}
                )
                fig_hist.update_layout(showlegend=False)
                st.plotly_chart(fig_hist, use_container_width=True)
                
            else:
                st.warning("Nenhum trade encontrado no período selecionado.")
        else:
            st.info("Nenhum trade encontrado. Adicione alguns trades para ver a análise avançada.")
    
    with tab5:
        # Format the main dataframe for display
        df_display = df.copy()
        df_display['Data'] = pd.to_datetime(df_display['Data']).dt.strftime('%d/%m/%Y')
        df_display['Quantidade de Pontos'] = df_display['Quantidade de Pontos'].apply(lambda x: f"{x:.2f}")
        df_display['Valor'] = df_display['Valor'].apply(lambda x: f"R$ {x:.2f}")
        
        # Trade list with filters
        # Robot filter
        col1, col2, col3 = st.columns([2, 2, 2])
        with col1:
            robot_options = ["Todos os Robôs"] + list(ROBOTS.keys())
            selected_filter = st.selectbox(
                "Filtrar por Robô:",
                robot_options,
                key="robot_filter",
                help="Selecione um robô para filtrar os trades"
            )
        with col2:
            st.markdown("⬇️ **Ir para o Fim**: Role para baixo")
        with col3:
            st.markdown("⬆️ **Ir para o Topo**: Role para cima")
        
        # Apply filter
        if selected_filter != "Todos os Robôs":
            df_filtered = df_display[df_display['Robô'] == selected_filter].copy()
            filtered_trades = [trade for trade in st.session_state.trades if trade['Robô'] == selected_filter]
        else:
            df_filtered = df_display.copy()
            filtered_trades = st.session_state.trades
        
        st.write(f"**Mostrando {len(df_filtered)} de {len(df_display)} trades**")
        
        # Table headers
        col1, col2, col3, col4, col5, col6, col7, col8, col9 = st.columns([1.2, 0.8, 0.8, 0.8, 1, 1.5, 1.2, 0.8, 0.8])
        col1.write("**Data**")
        col2.write("**Tipo**")
        col3.write("**Entrada**")
        col4.write("**Saída**")
        col5.write("**Pontos**")
        col6.write("**Valor**")
        col7.write("**Robô**")
        col8.write("**Contratos**")
        col9.write("**Ação**")
        st.divider()
        
        # Display trades with edit option
        for i, (index, row) in enumerate(df_filtered.iterrows()):
            with st.container():
                col1, col2, col3, col4, col5, col6, col7, col8, col9 = st.columns([1.2, 0.8, 0.8, 0.8, 1, 1.5, 1.2, 0.8, 0.8])
                
                col1.write(f"**{row['Data']}**")
                col2.write(row['Compra ou Venda'])
                col3.write(f"{int(row['Entrada'])}")
                col4.write(f"{int(row['Saída'])}")
                col5.write(row['Quantidade de Pontos'])
                
                # Find original trade index in unfiltered data
                original_index = next((idx for idx, trade in enumerate(st.session_state.trades) 
                                     if (trade['Data'] == filtered_trades[i]['Data'] and 
                                         trade['Entrada'] == filtered_trades[i]['Entrada'] and
                                         trade['Saída'] == filtered_trades[i]['Saída'] and
                                         trade['Robô'] == filtered_trades[i]['Robô'])), i)
                
                # Enhanced value display for Copy Bit with contracts
                original_trade = filtered_trades[i]
                contracts = original_trade.get('Contratos', 1)
                
                if original_trade['Robô'] == "Copy Bit" and contracts > 1:
                    base_value = float(original_trade['Valor']) / contracts
                    col6.write(f"R$ {base_value:.2f} x {contracts}")
                    col6.write(f"**= {row['Valor']}**")
                else:
                    col6.write(row['Valor'])
                
                col7.write(row['Robô'])
                
                # Contracts column
                if original_trade['Robô'] == "Copy Bit":
                    col8.write(f"**{contracts}**")
                else:
                    col8.write("-")
                
                if col9.button("✏️", key=f"edit_{original_index}_{i}", help="Editar trade"):
                    st.session_state.edit_mode = True
                    st.session_state.edit_index = original_index
                    st.rerun()
                
                st.divider()
        
        # Bottom summary
        st.markdown("---")
        if selected_filter != "Todos os Robôs":
            st.write(f"**{selected_filter}: {len(df_filtered)} trades | Total geral: {len(df_display)} trades**")
        else:
            st.write(f"**Total: {len(df_display)} trades registrados**")
        st.markdown("💡 **Dica**: Use o filtro por robô para encontrar trades específicos rapidamente")
    
else:
    st.info("Nenhum trade cadastrado ainda. Adicione seu primeiro trade usando o menu lateral.")

