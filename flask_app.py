from flask import Flask, render_template, request, redirect, url_for
import pandas as pd
import numpy as np
import os
import warnings

# Suppress warnings
warnings.filterwarnings("ignore")

# --- GLOBAL VARIABLES & DATA LOADING SETUP ---

# Parameters matching your 156-record integrated data (2021)
CROPS = ['BAJRA', 'GROUNDNUT', 'JOWAR', 'MAIZE', 'POTATO', 'RAGI', 'RICE', 'SUNFLOWER', 'TUR', 'WHEAT']
STATES = ['KARNATAKA']
SAMPLE_DISTRICTS_KA = ['BAGALKOTE', 'BENGALURU - URBAN', 'BELAGAVI', 'MANDYA']

integrated_df = pd.DataFrame()
app = Flask(__name__) 

def load_data_foundation():
    """Loads the single, final, integrated CSV file for the app."""
    global integrated_df
    
    # Check for file existence
    if not os.path.exists('integrated_master_data.csv'):
        print("FATAL ERROR: 'integrated_master_data.csv' not found.")
        return 

    # Load the Master File (The Cleaned Output)
    try:
        integrated_df = pd.read_csv('integrated_master_data.csv')
        
        # Ensure final consistency for filtering in Q&A functions
        integrated_df['State_Name'] = integrated_df['State_Name'].str.upper().str.strip()
        integrated_df['District_Name'] = integrated_df['District_Name'].str.upper().str.strip()
        integrated_df['Crop_Name'] = integrated_df['Crop_Name'].str.upper().str.strip()
        integrated_df['SUBDIVISION'] = integrated_df['SUBDIVISION'].str.upper().str.strip()
        
        # Check for the contextual analysis column
        if 'HISTORICAL_MEAN_ANNUAL_RAINFALL' not in integrated_df.columns:
             print("Data Load Warning: 'HISTORICAL_MEAN_ANNUAL_RAINFALL' column is missing.")
        
        print("Data loaded and cleaned successfully.")

    except Exception as e:
        print(f"Error loading or cleaning data: {e}")

# --- ANALYSIS FUNCTIONS (The working core) ---

def compare_district_production(df, state, district1, district2, crop):
    """Compares the total production of a crop in two districts over the available year (2021)."""
    
    df_filtered = df[
        (df['State_Name'] == state.upper()) &
        (df['Crop_Name'] == crop.upper()) &
        (df['District_Name'].isin([district1.upper(), district2.upper()]))
    ].copy()
    
    if df_filtered.empty:
        return f"I found no 2021 production data for {crop.capitalize()} in districts {district1} and {district2} for {state}."

    district_comparison = df_filtered.groupby('District_Name')['Production_Tonnes'].sum().sort_values(ascending=False)
    
    d1_prod = district_comparison.get(district1.upper(), 0)
    d2_prod = district_comparison.get(district2.upper(), 0)

    winner = district_comparison.index[0]
    
    result = (
        f"🏆 **2021 Production Comparison for {crop.capitalize()} in {state}:**<br>"
        f"- **{district1.capitalize()}** Total Production: **{d1_prod:,.2f} Tonnes**<br>"
        f"- **{district2.capitalize()}** Total Production: **{d2_prod:,.2f} Tonnes**<br><br>"
        f"**Conclusion:** **{winner.capitalize()}** had the highest overall production in 2021."
    )
    return result

def analyze_contextual_rainfall(df, state, crop):
    """Provides contextual analysis of 2021 production against historical mean rainfall."""
    
    df_filtered = df[
        (df['State_Name'] == state.upper()) &
        (df['Crop_Name'] == crop.upper())
    ].copy()
    
    if df_filtered.empty:
        return f"I found no data for {crop.capitalize()} in {state} to analyze context."
    
    total_2021_production = df_filtered['Production_Tonnes'].sum()
    
    if 'HISTORICAL_MEAN_ANNUAL_RAINFALL' not in df_filtered.columns:
        return "<b>Data Error:</b> Cannot perform Contextual Analysis. Required data is missing."

    avg_historical_rainfall = df_filtered.groupby('SUBDIVISION')['HISTORICAL_MEAN_ANNUAL_RAINFALL'].first().mean()
    
    result = (
        f"🌧️ <b>Contextual Analysis: {crop.capitalize()} in {state} (2021)</b><br>"
        f"<b>(Data Integrity Note: Time-series correlation is impossible due to the data gap. We use long-term historical context instead.)</b><br>"
        f"---<br>"
        f"- <b>Total 2021 Production:</b> <b>{total_2021_production:,.2f} Tonnes</b><br>"
        f"- <b>Regional Rainfall Context:</b> The relevant Karnataka subdivisions historically average <b>{avg_historical_rainfall:,.2f} mm</b> of annual rainfall (1901–2015 mean).<br><br>"
        f"<b>Conclusion:</b> This analysis provides a stable climatic benchmark for assessing 2021's single-year performance."
    )
    return result

# --- QUERY ROUTING ---

def execute_query(df, query):
    """Determines the user's intent and executes the appropriate analysis function."""
    query_text_upper = query.upper().strip()
    
    # 1. Route for Comparison (COMPARE)
    if "COMPARE" in query_text_upper:
        districts = [d for d in SAMPLE_DISTRICTS_KA if d in query_text_upper]
        crops = [c for c in CROPS if c in query_text_upper]

        if len(districts) >= 2 and crops:
            return compare_district_production(df, 'KARNATAKA', districts[0], districts[1], crops[0])

    # 2. Route for Contextual Analysis (CONTEXT/TREND/RAINFALL)
    elif "CONTEXT" in query_text_upper or "TREND" in query_text_upper or "RAINFALL" in query_text_upper:
        crops = [c for c in CROPS if c in query_text_upper]
        
        if crops:
            return analyze_contextual_rainfall(df, 'KARNATAKA', crops[0])
    
    # 3. Handle Greetings/General Queries (Basic Fallback)
    elif any(word in query_text_upper for word in ["HELLO", "HI", "WHAT", "HOW", "CAN", "ANSWER", "GREETINGS"]):
        return (
            "Hello! I am Project Samarth. I specialize in agri-climate analysis for **Karnataka**.<br>"
            "Please ask one of my two specific functions to begin the analysis:<br>"
            "1. **COMPARE production:** (e.g., 'Compare RICE production in BAGALKOTE and BELAGAVI.')<br>"
            "2. **CONTEXTUAL analysis:** (e.g., 'What is the rainfall context for MAIZE in Karnataka?')"
        )

    # Default/Error response
    return (
        f"I'm sorry, I can only perform the **COMPARE** and **CONTEXTUAL** analyses on Karnataka data. "
        f"Please refine your query."
    )

# --- DYNAMIC MESSAGE GENERATOR FUNCTIONS ---

def get_category_placeholder(category):
    """Provides a specific example query based on the selected category, without stars/bullets."""
    if category == 'Climate':
        return "What is the rainfall context for RICE in Karnataka?"
    elif category == 'Crop':
        return "Compare BAJRA production in BAGALKOTE and MANDYA."
    elif category == 'Karnataka':
        return "What is the production context for POTATO in Karnataka?"
    elif category == 'Advice':
        return "Compare MAIZE production in BELAGAVI and BENGALURU - URBAN."
    return "Compare RICE production in BAGALKOTE and BELAGAVI." # Default

def generate_welcome_message(category):
    """Generates a tailored, professional welcome message."""
    
    base_msg = "I am an intelligent agent focused on <b>Karnataka (2021 production data)</b>. I provide <b>contextual, high-integrity agri-climate insights</b>."
    
    if category == 'Climate':
        return (
            f"<b>Focus Area: Climate & Rainfall.</b> {base_msg}<br>"
            f"You are currently enabled for <b>Contextual Analysis</b> against historical rainfall data."
        )
    elif category == 'Crop':
        return (
            f"<b>Focus Area: Crop Production.</b> {base_msg}<br>"
            f"You are currently enabled for <b>District Comparative Analysis</b>."
        )
    elif category == 'Karnataka':
         return (
            f"<b>Focus Area: Regional Analysis.</b> {base_msg}<br>"
            f"Our data is purely regional. You can perform both <b>Comparative</b> and <b>Contextual</b> analyses."
        )
    elif category == 'Advice':
        return (
            f"<b>Focus Area: Insights & Advice.</b> {base_msg}<br>"
            f"To generate data-backed insights, please use the core analysis functions (Comparative or Contextual)."
        )
    else:
        # Default welcome message 
        return (
            f"{base_msg}<br><br>"
            f"Please ask one of the following specific questions to begin the analysis:"
        )

# --- FLASK ROUTING ---

@app.route('/', methods=['GET'])
def dashboard(): 
    """Renders the dashboard page (the main entry point)."""
    return render_template('dashboard.html')

@app.route('/chat', methods=['GET'])
def show_chat():
    """Renders the main chat page with an optional specific welcome message or passed query."""
    category = request.args.get('category')
    initial_query = request.args.get('query')
    
    welcome_message = generate_welcome_message(category)
    category_placeholder = get_category_placeholder(category) # Get specific placeholder
    
    return render_template('chat_interface.html', 
                           result_text=None, 
                           welcome_message=welcome_message, 
                           category=category, 
                           initial_query=initial_query,
                           category_placeholder=category_placeholder) # Pass placeholder

@app.route('/answer', methods=['POST'])
def answer_query():
    """Handles the user's submitted query on the chat interface."""
    query = request.form['user_query']
    category = request.form.get('category_hidden') # Get hidden category state

    if integrated_df.empty:
        load_data_foundation()
    
    if integrated_df.empty:
        result_text = "System Error: Data foundation failed to load. Check console for file errors."
    else:
        result_text = execute_query(integrated_df, query)
        
    welcome_message = generate_welcome_message(category)
    category_placeholder = get_category_placeholder(category) # Get specific placeholder
            
    return render_template('chat_interface.html', 
                           result_text=result_text, 
                           query=query, 
                           welcome_message=welcome_message, 
                           category=category,
                           category_placeholder=category_placeholder) # Pass placeholder


# --- START SERVER ---
if __name__ == '__main__':
    load_data_foundation()
    if not integrated_df.empty:
        print("Starting Flask app...")
        app.run(debug=True, port=8003)
    else:
        print("Application stopped due to data loading failure.")
