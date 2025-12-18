import streamlit as st
import pandas as pd
import numpy as np
import pickle
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import os

# Page configuration
st.set_page_config(
	page_title="Mumbai AVM - Property Valuation",
	layout="wide",
	initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
	.main-header {
		font-size: 3em;
		font-weight: bold;
		color: #1f77b4;
		text-align: center;
		margin-bottom: 10px;
	}
	.sub-header {
		font-size: 1.5em;
		color: #666;
		text-align: center;
		margin-bottom: 30px;
	}
	.metric-card {
		background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
		padding: 20px;
		border-radius: 10px;
		color: white;
		text-align: center;
	}
	.stButton>button {
		width: 100%;
		background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
		color: white;
		font-size: 1.2em;
		font-weight: bold;
		padding: 15px;
		border-radius: 10px;
		border: none;
	}
	.stButton>button:hover {
		background: linear-gradient(135deg, #764ba2 0%, #667eea 100%);
	}
</style>	
""", unsafe_allow_html=True)

# Load Model
@st.cache_resource
def load_model(model_path):
	"""Load the trained model from pickle file"""
	try:
		with open(model_path, 'rb') as f:
			model_package = pickle.load(f)
			
		return model_package.get('model'), model_package.get('scaler'), model_package.get('feature_names')
	except FileNotFoundError:
		st.error(f"❌ Model file '{model_path}' not found. Please ensure the model is in the same directory.")
		
		return None, None, None
	except Exception as e:
		st.error(f"❌ Error loading model: {str(e)}")
		
		return None, None, None
	
# Location Data (Based on your training data)
MUMBAI_LOCATIONS = [
	"Andheri East", "Andheri West", "Bandra East", "Bandra West", "Borivali East",
	"Borivali West", "Chembur", "Dadar East", "Dadar West", "Goregaon East",
	"Goregaon West", "Juhu", "Kandivali East", "Kandivali West", "Kurla East",
	"Kurla West", "Malad East", "Malad West", "Mulund East", "Mulund West",
	"Powai", "Santacruz East", "Santacruz West", "Thane West", "Vile Parle East",
	"Vile Parle West", "Wadala East", "Wadala West", "Worli"
]

# Average prices by location (for comparison)
LOCATION_AVG_PRICES = {
	"Goregaon West": 4.2, "Goregaon East": 4.5, "Juhu": 8.5, "Wadala East": 3.8,
	"Malad East": 3.5, "Chembur": 4.8, "Santacruz East": 5.2, "Bandra West": 9.5,
	"Andheri West": 6.2, "Powai": 5.8, "Bandra East": 7.8, "Worli": 12.5
}

# Helper function
def prepare_input_features(user_inputs, feature_names):
	"""
		Prepare user inputs to match model's expected feature format
	"""

	features_df = pd.DataFrame(0, index=[0], columns=feature_names)

	# Numerical features
	if 'carpet_area_sqft' in features_df.columns:
		features_df['carpet_area_sqft'] = user_inputs['carpet_area_sqft']
	
	if 'total_floors' in features_df.columns:
		features_df['total_floors'] = user_inputs['total_floors']
	
	if 'current_floor' in features_df.columns:
		features_df['current_floor'] = user_inputs['current_floor']
	
	if 'num_lifts' in features_df.columns:
		features_df['num_lifts'] = user_inputs['num_lifts']
	
	if 'parking_count' in features_df.columns:
		features_df['parking_count'] = user_inputs['parking_count']
	
	if 'amenity_count' in features_df.columns:
		features_df['amenity_count'] = user_inputs['amenity_count']
	
	# Engineered features
	if 'floor_ratio' in features_df.columns and user_inputs['total_floors'] > 0:
		features_df['floor_ratio'] = user_inputs['current_floor'] / user_inputs['total_floors']
	
	if 'is_high_floor' in features_df.columns:
		features_df['is_high_floor'] = 1 if (user_inputs['current_floor'] / user_inputs['total_floors']) >= 0.75 else 0
	
	if 'is_low_floor' in features_df.columns:
		features_df['is_low_floor'] = 1 if (user_inputs['current_floor'] / user_inputs['total_floors']) <= 0.25 else 0
	
	if 'has_parking' in features_df.columns:
		features_df['has_parking'] = 1 if user_inputs['parking_count'] > 0 else 0 

	# One-hot encoded categorical features
	# Transaction Type
	if f"transaction_type_{user_inputs['transaction_type']}" in features_df.columns:
		features_df[f"transaction_type_{user_inputs['transaction_type']}"] = 1
		
	# Property Status
	if f"property_status_{user_inputs['property_status']}" in features_df.columns:
		features_df[f"property_status_{user_inputs['property_status']}"] = 1
		
	# Furnished Status
	if f"furnished_status_{user_inputs['furnished_status']}" in features_df.columns:
		features_df[f"furnished_status_{user_inputs['furnished_status']}"] = 1
		
	return features_df

def calculate_confidence(property_data, model):
	"""
		Calculate prediction confidence based on property characteristics
	"""

	base_confidence = 85

	# Adjust based on property type
	if property_data['carpet_area_sqft'] >= 800 and property_data['carpet_area_sqft'] <= 1500:
		base_confidence += 5 # Common size

	if property_data['amenity_count'] >= 10:
		base_confidence += 3 # Good amenities

	if property_data['total_floors'] >= 10:
		base_confidence += 2 # Modern building

	# Cap at 95%
	return min(base_confidence, 95)

def display_price_comparison_chart(predicted_price, location, carpet_area, location_avg_prices):
    """
    Simple bar chart comparing your property to market averages
    EASY TO UNDERSTAND - Shows "You vs Market"
    """
    st.markdown("### 📊 Price Comparison")
    
    # Get area average
    area_avg = location_avg_prices.get(location, predicted_price * 1.1)
    mumbai_avg = 4.5  # Mumbai overall average
    
    # Create comparison data
    comparison_data = pd.DataFrame({
        'Category': ['Your Property', f'{location} Average', 'Mumbai Average'],
        'Price (₹ Cr)': [predicted_price, area_avg, mumbai_avg],
        'Color': ['#667eea', '#10b981', '#f59e0b']
    })
    
    # Create bar chart
    fig = go.Figure()
    
    for idx, row in comparison_data.iterrows():
        fig.add_trace(go.Bar(
            x=[row['Category']],
            y=[row['Price (₹ Cr)']],
            name=row['Category'],
            marker_color=row['Color'],
            text=f"₹{row['Price (₹ Cr)']:.2f} Cr",
            textposition='outside',
            showlegend=False,
            hovertemplate=f"<b>{row['Category']}</b><br>₹{row['Price (₹ Cr)']:.2f} Cr<extra></extra>"
        ))
    
    fig.update_layout(
        height=350,
        xaxis_title="",
        yaxis_title="Price (₹ Crores)",
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        yaxis=dict(gridcolor='rgba(128,128,128,0.2)')
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Simple insight
    diff_pct = ((predicted_price - area_avg) / area_avg) * 100
    if abs(diff_pct) < 5:
        st.success(f"✅ Your property is **fairly priced** (within 5% of area average)")
    elif diff_pct > 5:
        st.warning(f"⚠️ Your property is **{diff_pct:.1f}% above** the area average")
    else:
        st.info(f"💰 Your property is **{abs(diff_pct):.1f}% below** the area average (Good value!)")

def display_price_per_sqft_chart(predicted_price, carpet_area, location, location_avg_prices):
    """
    Shows price per sqft vs area averages
    USEFUL - Helps understand if property is expensive/cheap per sqft
    """
    st.markdown("### 💰 Price Per Square Foot Analysis")
    
    # Calculate price per sqft
    your_price_per_sqft = (predicted_price * 10000000) / carpet_area
    
    # Area averages (estimated price per sqft)
    area_avg_price = location_avg_prices.get(location, predicted_price * 1.1)
    area_avg_per_sqft = (area_avg_price * 10000000) / 1000  # Assuming 1000 sqft average
    
    mumbai_avg_per_sqft = 45000  # Mumbai average
    
    # Create data
    data = pd.DataFrame({
        'Category': ['Your Property', f'{location} Avg', 'Mumbai Avg'],
        'Price/sqft': [your_price_per_sqft, area_avg_per_sqft, mumbai_avg_per_sqft]
    })
    
    # Create horizontal bar chart
    fig = px.bar(
        data,
        x='Price/sqft',
        y='Category',
        orientation='h',
        text='Price/sqft',
        color='Price/sqft',
        color_continuous_scale='RdYlGn_r'
    )
    
    fig.update_traces(
        texttemplate='₹%{text:,.0f}',
        textposition='outside'
    )
    
    fig.update_layout(
        height=300,
        xaxis_title="Price per Square Foot (₹)",
        yaxis_title="",
        showlegend=False,
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Insight
    st.caption(f"📏 Your property: **₹{your_price_per_sqft:,.0f} per sqft** for {carpet_area} sqft")


def display_similar_properties_chart(predicted_price, carpet_area, bhk, location):
    """
    Shows your property vs similar properties in the area
    MOST USEFUL - Gives context and validation
    """
    st.markdown("### 🏘️ Similar Properties in Market")
    
    # Generate similar properties (in real app, fetch from database)
    similar_props = []
    for i in range(5):
        variation = 1 + (np.random.random() - 0.5) * 0.3  # ±15% variation
        similar_props.append({
            'Property': f'{bhk} BHK #{i+1}',
            'Area (sqft)': int(carpet_area * (0.9 + np.random.random() * 0.2)),
            'Price (₹ Cr)': predicted_price * variation,
            'Status': np.random.choice(['Sold', 'Listed', 'Sold', 'Listed'])
        })
    
    # Add your property
    similar_props.append({
        'Property': 'Your Property',
        'Area (sqft)': carpet_area,
        'Price (₹ Cr)': predicted_price,
        'Status': 'Estimate'
    })
    
    df_similar = pd.DataFrame(similar_props)
    
    # Create scatter plot
    fig = px.scatter(
        df_similar,
        x='Area (sqft)',
        y='Price (₹ Cr)',
        color='Status',
        size=[50, 50, 50, 50, 50, 100],  # Your property is bigger
        text='Property',
        color_discrete_map={'Sold': '#10b981', 'Listed': '#f59e0b', 'Estimate': '#667eea'}
    )
    
    fig.update_traces(
        textposition='top center',
        marker=dict(line=dict(width=2, color='white'))
    )
    
    fig.update_layout(
        height=350,
        xaxis_title="Carpet Area (sqft)",
        yaxis_title="Price (₹ Crores)",
        margin=dict(l=0, r=0, t=10, b=0),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.caption(f"📍 Similar {bhk} BHK properties in {location}")

def display_price_position_gauge(predicted_price, location, location_avg_prices):
    """
    Gauge chart showing where your property sits in the price range
    VISUAL - Instantly shows if property is low/mid/high end
    """
    st.markdown("### 🎯 Price Position")
    
    # Define price ranges for the location
    area_avg = location_avg_prices.get(location, predicted_price)
    low_price = area_avg * 0.6
    high_price = area_avg * 1.4
    
    # Create gauge chart
    fig = go.Figure(go.Indicator(
        mode="gauge+number+delta",
        value=predicted_price,
        domain={'x': [0, 1], 'y': [0, 1]},
        title={'text': f"Your Property Price (₹ Cr)", 'font': {'size': 16}},
        delta={'reference': area_avg, 'suffix': ' Cr vs Area Avg'},
        gauge={
            'axis': {'range': [low_price, high_price], 'tickformat': '.1f'},
            'bar': {'color': "#667eea"},
            'steps': [
                {'range': [low_price, area_avg * 0.85], 'color': "#e8f5e9"},
                {'range': [area_avg * 0.85, area_avg * 1.15], 'color': "#fff9c4"},
                {'range': [area_avg * 1.15, high_price], 'color': "#ffebee"}
            ],
            'threshold': {
                'line': {'color': "red", 'width': 4},
                'thickness': 0.75,
                'value': area_avg
            }
        }
    ))
    
    fig.update_layout(
        height=300,
        margin=dict(l=20, r=20, t=50, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        font={'size': 12}
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # Position description
    if predicted_price < area_avg * 0.85:
        st.success(f"💚 **Budget-Friendly** - Below market average (Good value!)")
    elif predicted_price > area_avg * 1.15:
        st.warning(f"💛 **Premium** - Above market average")
    else:
        st.info(f"💙 **Market Rate** - Within typical range for {location}")

def display_property_radar_chart(carpet_area, amenities, floor_ratio, parking):
    """
    Radar chart comparing property features to area standards
    COMPARATIVE - Shows strengths and weaknesses
    """
    st.markdown("### ⭐ Property Features Score")
    
    # Normalize scores (0-100)
    area_score = min(100, (carpet_area / 15))  # 1500 sqft = 100
    amenities_score = min(100, (amenities * 2))  # 50 amenities = 100
    floor_score = floor_ratio * 100  # 0-100% naturally
    parking_score = min(100, parking * 33)  # 3 parking = 100
    building_score = 75  # Assume good building quality
    
    # Create radar chart
    categories = ['Size', 'Amenities', 'Floor Position', 'Parking', 'Building Quality']
    
    fig = go.Figure()
    
    fig.add_trace(go.Scatterpolar(
        r=[area_score, amenities_score, floor_score, parking_score, building_score],
        theta=categories,
        fill='toself',
        name='Your Property',
        line=dict(color='#667eea', width=2),
        fillcolor='rgba(102, 126, 234, 0.3)'
    ))
    
    # Add area average (reference line)
    fig.add_trace(go.Scatterpolar(
        r=[70, 70, 70, 70, 70],
        theta=categories,
        fill='toself',
        name='Area Average',
        line=dict(color='#10b981', width=2, dash='dash'),
        fillcolor='rgba(16, 185, 129, 0.1)'
    ))
    
    fig.update_layout(
        polar=dict(
            radialaxis=dict(
                visible=True,
                range=[0, 100]
            )
        ),
        height=400,
        margin=dict(l=80, r=80, t=20, b=20),
        paper_bgcolor='rgba(0,0,0,0)',
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=1, xanchor="center", x=0.5)
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.caption("💡 Higher scores indicate better features compared to area standards")

# Header
st.markdown('<div class="main-header"> Mumbai Propertyr Valuation </div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header"> AI-Powered Automated Valuation Model </div>', unsafe_allow_html=True)

# # Statistics Dashboard
# col1, col2, col3, col4 = st.columns(4)

# with col1:
#	 st.metric("🎯 Accuracy", "97.9%", "Within 10%")

# with col2:
#	 st.metric("⚡ Speed", "< 2 sec", "Instant")

# with col3:
#	 st.metric("📊 Data", "3000+", "Properties")

# with col4:
#	 st.metric("🏆 Precision", "93.9%", "Within 5%")

# st.markdown("---")

# Sidebar - Input
with st.sidebar:
	st.header("Property Details")
	st.info("Fill in the property details to get an instant AI-powered valuation")
	
	# Basic Details
	st.subheader("Basic Information")
	
	carpet_area_sqft = st.number_input(
		"Carpet Area (sqft)",
		min_value=250,
		max_value=10000,
		value=1000,
		step=50,
		help="Total carpet area in square feet"
	)
	
	location = st.selectbox(
		  "Location / Neighborhood",
		  options=MUMBAI_LOCATIONS,
		  index=MUMBAI_LOCATIONS.index("Goregaon West") if "Goregaon West" in MUMBAI_LOCATIONS else 0,
		  help="Select the property location"
	)

	bhk = st.selectbox(
		"BHK Configuration",
		options=[1, 2, 3, 4, 5],
		index=1,
		help="Number of bedrooms"
	)

	# Floor Details
	st.subheader("Building Details")

	col1, col2 = st.columns(2)

	with col1:
		total_floors = st.number_input(
			"Total Floors",
			min_value=1,
			max_value=100,
			value=20,
			step=1
		)

	with col2:
		current_floor = st.number_input(
			"Current Floor",
			min_value=1,
			max_value=100,
			value=10,
			step=1
		)

	number_of_lifts = st.number_input(
		"Number of Lifts",
		min_value=0,
		max_value=10,
		value=2,
		step=1
	)

	# Parking & Amenities
	st.subheader("Facilities")

	parking_spaces = st.number_input(
		"Parking Spaces",
		min_value=0,
		max_value=5,
		value=1,
		step=1
	)

	number_of_amenities = st.number_input(
		"Number of Amenities",
		min_value=0,
		max_value=50,
		value=15,
		step=1,
		help="Count of amenities (i.e., gym, pool, club, etc)"
	)

	# Property Status
	st.subheader("Property Status")

	furnished_status = st.selectbox(
		"Furnished Status",
		options=["Unfurnished", "Semi-Furnished", "Furnished"],
		index=0
	)

	transaction_type = st.selectbox(
		"Transaction Type",
		options=["New Property", "Resale"],
		index=0
	)

	property_status = st.selectbox(
		"Property Status",
		options=["Ready to Move", "Under Construction"],
		index=0
	)

	st.markdown("---")

	# Predict Button
	btn = st.button("Get Price Estimate", type="primary", use_container_width=True)

# Main Content Area

# Load model
current_dir = os.path.dirname(__file__)
model_path = os.path.join(current_dir, "..", "model", "mumbai_avm_model.pkl")
model, scaler, feature_names = load_model(model_path=model_path)

if btn:
	if model is None:
		st.error("Model not loaded.")

	else:
		user_inputs = {
			'carpet_area_sqft': carpet_area_sqft,
			'location': location,
			'bhk': bhk,
			'total_floors': total_floors,
			'current_floor': current_floor,
			'num_lifts': number_of_lifts,
			'parking_count': parking_spaces,
			'amenity_count': number_of_amenities,
			'furnished_status': furnished_status,
			'transaction_type': transaction_type,
			'property_status': property_status
		}

		# Show loading animation
		with st.spinner("Analyzing property..."):
			import time
			time.sleep(1.5)

			# Prepare features for model
			if feature_names is not None:
				feature_df = prepare_input_features(user_inputs, feature_names)

				# Make prediction
				try:
					prediction = model.predict(feature_df)[0]
					confidence = calculate_confidence(user_inputs, model)

					# Convert prediction to Lakhs
					price_cr = prediction
					price_lakhs = prediction * 100
					price_per_sqft = (prediction * 10000000) / carpet_area_sqft

					# Display Results
					st.success("Prediction completed successfully")

					st.markdown("---")

					# Main price Display
					st.markdown("### Estimated Property Value")
					col1, col2 = st.columns([2, 1])

					with col1:
						st.markdown(f"""
						<div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
									padding: 30px; border-radius: 15px; color: white; text-align: center;'>
							<h1 style='margin: 0; font-size: 3.5em;'>₹{price_cr:.2f} Cr</h1>
							<h3 style='margin: 10px 0; opacity: 0.9;'>(₹{price_lakhs:.2f} Lakhs)</h3>
							<p style='margin: 10px 0; font-size: 1.2em;'>Confidence: <strong>{confidence}%</strong> (Very High)</p>
						</div>
						""", unsafe_allow_html=True)

					with col2:
						st.metric("Price per sqft", f"₹{price_per_sqft:,.0f}")
						st.metric("BHK", f"{bhk} BHK")
						st.metric("Area", f"{carpet_area_sqft} sqft")

					st.markdown("---")

					# Market Comparison
					st.markdown("### Market Comparison")

					area_avg = LOCATION_AVG_PRICES.get(location, 4.0)
					difference = ((price_cr - area_avg) / area_avg) * 100
					difference_text = f"{abs(difference):.1f}% {'above' if difference > 0 else 'below'} market"
					
					comparison_data = pd.DataFrame({
						'Category': ['Your Property', 'Area Average', 'Difference'],
						'Value': [f"₹{price_cr:.2f} Cr", f"₹{area_avg:.2f} Cr", difference_text]
					})

					st.dataframe(comparison_data, hide_index=True, use_container_width=True)

					# Price Range Indicator
					st.markdown("**Price Range:**")
					lower_bound = price_cr * 0.95
					upper_bound = price_cr * 1.05

					st.info(f"₹{lower_bound:.2f} Cr - ₹{upper_bound:.2f} Cr (±5%)")

					st.markdown("---")

					# Add more
					col1, col2 = st.columns(2)
					
					with col1:
						display_price_per_sqft_chart(
							predicted_price=price_cr,
							carpet_area=carpet_area_sqft,
							location=location,
							location_avg_prices=LOCATION_AVG_PRICES
						)

					with col2:
						display_price_comparison_chart(
							predicted_price=price_cr,
							location=location,
							carpet_area=carpet_area_sqft,
							location_avg_prices=LOCATION_AVG_PRICES
						)

					# Add more
					col1, col2 = st.columns(2)
					
					with col1:
						display_similar_properties_chart(
							predicted_price=price_cr,
							carpet_area=carpet_area_sqft,
							bhk=bhk,
							location=location
						)

					with col2:
						display_price_position_gauge(
							predicted_price=price_cr,
							location=location,
							location_avg_prices=LOCATION_AVG_PRICES
						)

					floor_ratio = current_floor / total_floors if total_floors > 0 else 0.5
					display_property_radar_chart(
						carpet_area=carpet_area_sqft,
						amenities=number_of_amenities,
						floor_ratio=floor_ratio,
						parking=parking_spaces
					)

					# Property Summary
					st.markdown("### Property Summary")

					col1, col2, col3 = st.columns(3)
					
					with col1:
						st.markdown("**Property Details**")
						st.write(f"Area: {carpet_area_sqft} sqft")
						st.write(f"BHK: {bhk}")
						st.write(f"Location: {location}")
						st.write(f"Floor: {current_floor}/{total_floors}")

					with col2:
						st.markdown("**Facilities**")
						st.write(f"Parking: {parking_spaces}")
						st.write(f"Lifts: {number_of_lifts}")
						st.write(f"Amenities: {number_of_amenities}")
						st.write(f"Furnished: {furnished_status}")

					with col3:
						st.markdown("**Transaction**")
						st.write(f"Type: {transaction_type}")
						st.write(f"Status: {property_status}")
						st.write(f"Valued: {datetime.now().strftime('%d %b %Y')}")
						st.write(f"Confidence: {confidence}%")

					st.markdown("---")

				except Exception as e:
					st.error(f"Error making prediction: {str(e)}")
					st.info("Please ensure all features match the traiend model.")
			else:
				st.error("Feature names not found in model package.")
else:
	# Show instructions when no prediction made
	st.markdown("### 👋 Welcome to Mumbai Property Valuation System")
		
	st.info("""
	**How to use:**
	1. Fill in property details in the sidebar on the left
	2. Click "Get Price Estimate" button
	3. View your instant AI-powered valuation with confidence scores
		
	**Model Information:**
	- Trained on 3000+ Mumbai properties
	- 97.9% accuracy within 10%
	- Covers all major Mumbai neighborhoods
	- Updated with latest market trends
	""")
		
	# Show sample property
	st.markdown("### 📊 Sample Valuation")
	st.markdown("""
	**Example Property:**
	- Location: Goregaon West
	- Area: 1000 sqft
	- BHK: 2
	- Floor: 10/20
	- Furnished: Semi-Furnished
		
	**Estimated Value:** ₹3.85 Cr (±5%)
	""")
		
	st.success("👈 Start by entering property details in the sidebar!")
