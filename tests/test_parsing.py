import pytest
from app.ingest.icp_pdf import parse_icp, ParsedICP
from app.ingest.leads import parse_csv


def test_parse_icp_basic():
    text = """
Company: Acme Digital
Goal: Generate 50 qualified leads per month

Services:
- SEO
- Google Ads
- Social Media

Pain Points:
- Low website traffic
- Poor conversion rates

Qualification Questions:
- Do you have a monthly marketing budget?
- Have you worked with an agency before?
- Are you looking to grow your business online?
"""
    parsed = parse_icp(text)
    assert "Acme" in parsed.company_name
    assert len(parsed.qual_questions) >= 2
    assert len(parsed.pain_points) >= 1


def test_parse_csv_basic():
    csv_data = """phone,first_name,email,source
9876543210,Priya,priya@example.com,website
8765432109,Rahul,rahul@example.com,fb_ad
1234567890,Invalid,bad@example.com,website
"""
    leads = list(parse_csv(csv_data))
    # Third row has invalid phone (starts with 1)
    assert len(leads) == 2
    assert leads[0].phone == "+919876543210"
    assert leads[0].first_name == "Priya"
    assert leads[1].phone == "+918765432109"


def test_parse_csv_handles_alternate_column_names():
    csv_data = """mobile,name,Email
9876543210,Suresh Kumar,suresh@example.com
"""
    leads = list(parse_csv(csv_data))
    assert len(leads) == 1
    assert leads[0].first_name == "Suresh"   # first word only
    assert leads[0].email == "suresh@example.com"
