import streamlit as st
import json
import os
import datetime
from azure.data.tables import TableServiceClient
from dotenv import load_dotenv

# Ensure env vars are loaded
load_dotenv()

from mule_analyzer import convert_raml_to_swagger, generate_logic_app_skeleton, generate_assessment_report

# --- CONFIGURATION ---
# Reuse the same connection string you used for the Vision Agent!
AZURE_CONN_STR = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
TABLE_NAME = "TABLE_NAME"

def save_to_table_storage(report_data):
    if not AZURE_CONN_STR:
        st.warning("⚠️ Storage Connection String not found. Audit log skipped.")
        return

    try:
        # 1. Connect
        service_client = TableServiceClient.from_connection_string(conn_str=AZURE_CONN_STR)
        table_client = service_client.create_table_if_not_exists(table_name=TABLE_NAME)

        # 2. Prepare Data (Table Storage doesn't like Lists/Arrays, so we convert them to Strings)
        entity = {
            "PartitionKey": report_data.get("risk_level", "Unknown"),  # Group by Risk
            "RowKey": f"{report_data.get('api_name', 'Unnamed')}_{datetime.datetime.now().timestamp()}",
            "ApiName": report_data.get("api_name", "Unknown"),
            "ComplexityScore": report_data.get("complexity_score", 0),
            "EstimatedHours": report_data.get("estimated_hours", 0),
            "Timestamp": str(datetime.datetime.now()),
            # Store full details as a JSON string because Tables can't hold lists
            "FullReportJson": json.dumps(report_data)
        }

        # 3. Insert
        table_client.create_entity(entity=entity)
        st.success(f"✅ Audit Log saved to Azure Table: {TABLE_NAME}")

    except Exception as e:
        st.error(f"❌ Storage Error: {e}")
# Page Config
st.set_page_config(page_title="MuleSoft to Azure AI Agent", layout="wide")

st.title("🚀 MuleSoft to Azure Migration Agent")
st.markdown("Upload a **RAML** file to generate a **Migration Strategy** and **Azure Artifacts**.")

# 1. File Uploader
uploaded_file = st.file_uploader("Upload RAML Definition", type=["raml", "txt"])

if uploaded_file is not None:
    # Read the file
    raml_content = uploaded_file.getvalue().decode("utf-8")
    
    # Show Preview
    with st.expander("📄 View Source RAML"):
        st.code(raml_content, language="yaml")

    # 2. The Magic Button
    if st.button("✨ Analyze & Convert", type="primary"):
        with st.spinner("AI is assessing complexity and architecting Azure solution..."):
            
            # --- PHASE 1: STRATEGIC ASSESSMENT (For the Lead/PM) ---
            report_json = generate_assessment_report(raml_content)
            
            if report_json:
                try:
                    report = json.loads(report_json)
                    save_to_table_storage(report)
                    st.divider()
                    st.header("📊 Migration Assessment Dashboard")
                    
                    # Metrics Row
                    m1, m2, m3 = st.columns(3)
                    m1.metric("Complexity Score", f"{report.get('complexity_score', 0)}/10")
                    
                    risk = report.get('risk_level', 'Unknown')
                    risk_delta = "-Low Risk" if risk == "Low" else ("High Risk" if risk == "High" else "Medium Risk")
                    risk_color = "inverse" if risk == "High" else "normal"
                    m2.metric("Risk Level", risk, delta=risk_delta, delta_color=risk_color)
                    
                    m3.metric("Est. Manual Effort", f"{report.get('estimated_hours', 0)} Hours")
                    
                    # Insights Row
                    c1, c2 = st.columns(2)
                    with c1:
                        st.subheader("⚠️ Key Challenges")
                        for ch in report.get('key_challenges', []):
                            st.warning(ch)

                    with c2:
                        st.subheader("💡 Recommendations")
                        for r in report.get('azure_recommendations', []):
                            st.info(r)
                            
                except json.JSONDecodeError:
                    st.error("Error parsing assessment report.")
            
            st.divider()
            st.subheader("🛠️ Technical Artifact Generation")
            
            # --- PHASE 2: ARTIFACT GENERATION ---
            swagger_json = convert_raml_to_swagger(raml_content)
            logic_app_json = generate_logic_app_skeleton(raml_content)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### ✅ 1. Azure APIM (Swagger)")
                if swagger_json:
                    st.download_button("Download swagger.json", swagger_json, "converted_swagger.json", "application/json")
                    st.json(json.loads(swagger_json), expanded=False)

            with col2:
                st.markdown("#### ✅ 2. Logic App Workflow")
                if logic_app_json:
                    st.download_button("Download logic_app.json", logic_app_json, "workflow.json", "application/json")
                    st.json(json.loads(logic_app_json), expanded=False)
                    
            st.success("Complete!")