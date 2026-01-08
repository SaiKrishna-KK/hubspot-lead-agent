# Example Lead Payloads

This document contains example payloads for testing the `/api/v1/intake` endpoint with different lead scenarios.

## High-Value Enterprise Lead

**Scenario**: Enterprise company seeking CRM migration with clear budget and timeline.

```json
{
  "name": "Sarah Chen",
  "email": "sarah.chen@techcorp.com",
  "company": "TechCorp Inc",
  "message": "We are looking to migrate from Salesforce to HubSpot for our sales team of 50 reps. We need this done within the next 2 months and have a budget of $75k. Our main pain point is the lack of marketing automation integration.",
  "phone": "+1-555-0123"
}
```

**Expected Output**:
- Intent: `sales`
- Lead Score: 85-95
- Urgency: `high`
- Suggested Services: CRM Migration, HubSpot Implementation, Marketing Automation

---

## Mid-Market Lead with Vague Requirements

**Scenario**: SMB with interest but unclear timeline and budget.

```json
{
  "name": "John Smith",
  "email": "john@smallbiz.io",
  "company": "SmallBiz Solutions",
  "message": "Hi, we're exploring HubSpot for our growing team. We currently use spreadsheets and some basic email tools. Would love to learn more about what you offer and pricing options.",
  "phone": "+1-555-0456"
}
```

**Expected Output**:
- Intent: `sales`
- Lead Score: 45-60
- Urgency: `medium` or `low`
- Suggested Services: HubSpot Implementation, Training

---

## Partnership Inquiry

**Scenario**: Another agency or vendor seeking partnership.

```json
{
  "name": "Maria Rodriguez",
  "email": "maria@digitalagency.com",
  "company": "Digital Agency Partners",
  "message": "We're a web development agency and many of our clients ask about HubSpot. We'd like to explore a referral partnership or co-delivery model. Do you have a partner program?",
  "phone": "+1-555-0789"
}
```

**Expected Output**:
- Intent: `partnership`
- Lead Score: 60-75
- Suggested Owner: `Partnerships`

---

## Support Request from Existing Client

**Scenario**: Current customer needs help.

```json
{
  "name": "David Kim",
  "email": "david@existingclient.com",
  "company": "Existing Client Co",
  "message": "We're having issues with our workflow automation. The lead scoring isn't updating properly and some emails aren't sending. Can someone from support take a look?",
  "phone": "+1-555-0147"
}
```

**Expected Output**:
- Intent: `support`
- Lead Score: 30-50
- Urgency: `high` (mentions issues)
- Suggested Owner: `Support`

---

## High-Urgency Implementation Request

**Scenario**: Urgent need with tight timeline.

```json
{
  "name": "Emily Watson",
  "email": "emily.watson@rapidgrowth.com",
  "company": "RapidGrowth Ventures",
  "message": "URGENT: Our current CRM contract ends in 3 weeks and we need to be live on HubSpot before then. We have 25 sales reps, need full marketing automation setup, and integration with our ERP. Budget is flexible if you can meet the timeline. Please call me ASAP at the number below.",
  "phone": "+1-555-0258"
}
```

**Expected Output**:
- Intent: `sales`
- Lead Score: 90-100
- Urgency: `critical`
- Timeline: "3 weeks"
- Services: HubSpot Implementation, Marketing Automation, Custom Integrations

---

## Complex Multi-Service Request

**Scenario**: Large lead with multiple needs across HubSpot ecosystem.

```json
{
  "name": "Robert Chang",
  "email": "robert.chang@enterprise.com",
  "company": "Enterprise Solutions Group",
  "message": "We're a B2B SaaS company looking for a HubSpot partner to handle: 1) Migration from Marketo and Salesforce, 2) Custom integration with our product API for usage data, 3) ABM strategy for our top 100 target accounts, 4) Ongoing optimization and reporting. We're targeting Q2 for go-live and have allocated $150k budget. Would like to set up a scoping call.",
  "phone": "+1-555-0369"
}
```

**Expected Output**:
- Intent: `sales`
- Lead Score: 95-100
- Urgency: `high`
- Budget: "$150,000"
- Timeline: "Q2"
- Services: CRM Migration, Custom Integrations, ABM, Reporting & Analytics

---

## Low-Quality/Spam Lead

**Scenario**: Generic, low-effort inquiry.

```json
{
  "name": "Alex",
  "email": "alex123@freemail.com",
  "message": "hey can u send me info about ur services and prices?",
  "phone": ""
}
```

**Expected Output**:
- Intent: `spam` or `sales` (low score)
- Lead Score: 0-25
- Urgency: `low`

---

## Content Marketing Inquiry

**Scenario**: Lead interested in content and SEO services.

```json
{
  "name": "Jessica Martinez",
  "email": "jessica@contentfirst.com",
  "company": "ContentFirst Media",
  "message": "We're looking to revamp our content strategy and improve SEO. We currently have a blog on WordPress but want to move to HubSpot CMS and implement a pillar-cluster model. We publish 20-30 articles per month and need help with keyword research, content optimization, and performance tracking.",
  "phone": "+1-555-0741"
}
```

**Expected Output**:
- Intent: `sales`
- Lead Score: 70-85
- Services: Content Strategy, SEO, CMS, Reporting & Analytics

---

## E-commerce Integration Request

**Scenario**: Online retailer wanting to connect their store.

```json
{
  "name": "Michael Torres",
  "email": "michael@shopexample.com",
  "company": "Shop Example",
  "message": "We run a Shopify store with about 10k monthly orders. We want to integrate with HubSpot to track customer behavior, send abandoned cart emails, and create personalized post-purchase campaigns. Looking for implementation and some ongoing automation support. Timeline is flexible but would like to start within the next month.",
  "phone": "+1-555-0852"
}
```

**Expected Output**:
- Intent: `sales`
- Lead Score: 75-85
- Services: E-commerce Integration, Marketing Automation
- Keywords: Shopify, abandoned cart

---

## Training and Enablement Request

**Scenario**: Company with HubSpot already but needs training.

```json
{
  "name": "Lisa Anderson",
  "email": "lisa@growingcompany.com",
  "company": "Growing Company LLC",
  "message": "We've been using HubSpot for 6 months but our team isn't utilizing it effectively. We need comprehensive training for our sales team (10 people) and marketing team (3 people). Also interested in getting HubSpot certified. What training packages do you offer?",
  "phone": "+1-555-0963"
}
```

**Expected Output**:
- Intent: `sales`
- Lead Score: 60-75
- Services: HubSpot Training & Certification, Sales Enablement

---

## Testing Tips

1. **Test with mock mode enabled** (`HUBSPOT_MOCK_MODE=true`) to see full workflow without CRM writes
2. **Check logs** for structured output showing each step of the analysis
3. **Verify RAG retrieval** by looking for relevant services in the follow-up email
4. **Compare processing times** (should be 2-5 seconds for most leads)
5. **Review generated follow-up emails** for personalization and tone

## cURL Examples

```bash
# High-value lead
curl -X POST "http://localhost:8000/api/v1/intake" \
  -H "Content-Type: application/json" \
  -d @- << 'EOF'
{
  "name": "Sarah Chen",
  "email": "sarah.chen@techcorp.com",
  "company": "TechCorp Inc",
  "message": "We are looking to migrate from Salesforce to HubSpot for our sales team of 50 reps. We need this done within the next 2 months and have a budget of $75k. Our main pain point is the lack of marketing automation integration.",
  "phone": "+1-555-0123"
}
EOF

# Support request
curl -X POST "http://localhost:8000/api/v1/intake" \
  -H "Content-Type: application/json" \
  -d @- << 'EOF'
{
  "name": "David Kim",
  "email": "david@existingclient.com",
  "company": "Existing Client Co",
  "message": "We're having issues with our workflow automation. The lead scoring isn't updating properly and some emails aren't sending. Can someone from support take a look?",
  "phone": "+1-555-0147"
}
EOF
```

## Python Example

```python
import requests

lead_data = {
    "name": "Sarah Chen",
    "email": "sarah.chen@techcorp.com",
    "company": "TechCorp Inc",
    "message": "We are looking to migrate from Salesforce to HubSpot...",
    "phone": "+1-555-0123"
}

response = requests.post(
    "http://localhost:8000/api/v1/intake",
    json=lead_data
)

result = response.json()
print(f"Lead Score: {result['lead_analysis']['lead_score']}")
print(f"Intent: {result['lead_analysis']['intent']}")
print(f"Summary: {result['lead_analysis']['summary']}")
```
