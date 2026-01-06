# EarningsAI Ecosystem Agent

Enterprise AI platform for financial document analysis, earnings comparison, and SAP data integration.

## Version: 1.0.15 (Stable - Production Ready)

### ✅ Current Features

- **PDF Document Processing**: Extract and analyze earnings reports, financial documents
- **Excel Data Analysis**: Process and compare financial data from Excel files
- **SAP Integration**: Connect to SAP systems via OData for financial data retrieval
- **HANA Vector Search**: Semantic search using embeddings in HANA database
- **Dublin Core Metadata**: Standardized metadata extraction and validation
- **MCP Tool Integration**: Model Context Protocol for extensible tool management

### 🏗️ Architecture

```
EarningsAI Platform
├─ Backend (Python/Flask)
│  ├─ Document Processing (PDF, Excel)
│  ├─ Embedding Generation (text-embedding-3-large)
│  ├─ Vector Storage (HANA DB)
│  └─ Query Processing (RAG)
├─ MCP Tools
│  ├─ SAP OData Connector
│  ├─ HANA Vector Search
│  ├─ PDF Processor
│  ├─ Excel Analyzer
│  └─ Dublin Core Metadata
├─ SAP BTP Deployment
│  ├─ Cloud Foundry
│  ├─ XSUAA Authentication
│  ├─ Destination Service
│  └─ AI Core Integration
└─ UI5 Frontend (Optional)
```

### 🚀 Deployment

**Platform**: SAP BTP Cloud Foundry  
**Build**: Multi-Target Application (MTA)  
**Services**:

- HANA Cloud Database
- Destination Service (SAP connectivity)
- AI Core (Embedding generation)
- Application Logs

**Deploy Command**:

```bash
mbt build -t .
cf deploy earningsai-platform_1.0.15.mtar
```

### 📊 Database Schema

**Tables**:

- `GENAI_EARNINGS_Q125_EMBEDDED_TRANSCRIPTS`
- `GENAI_EARNINGS_Q125_EMBEDDED_NON_TRANSCRIPTS`
- `GENAI_EARNINGS_Q125_EMBEDDED_EXCEL_NON_TRANSCRIPTS`

**Primary Key**: `CHUNK_ID` (UUID)  
**Vector Dimension**: 3072 (text-embedding-3-large)

### 🔧 Configuration

**Environment Variables**:

- `VCAP_SERVICES`: SAP BTP service bindings
- `FLASK_ENV`: production
- `FLASK_APP`: server.py

**MCP Configuration**: See `mcp_config.json`

### 📝 Recent Updates (v1.0.15)

- ✅ Fixed CHUNK_ID primary key implementation
- ✅ Resolved Cloud Foundry caching issues
- ✅ Optimized embedding storage pipeline
- ✅ Enhanced PDF processing diagnostics
- ✅ Destination-based database connections

### 🎯 Roadmap

**Next Steps**:

- [ ] Implement A2A (Agent-to-Agent) protocol
- [ ] Add agent card for capability discovery
- [ ] Enable orchestrator agent integration
- [ ] Extend MCP tool ecosystem
- [ ] Multi-agent collaboration support

### 📚 Documentation

- [Deployment Guide](DEPLOYMENT_GUIDE.md)
- [A2A Integration Plan](A2A_INTEGRATION_PLAN.md) _(Coming Soon)_
- [Agent Card Specification](AGENT_CARD_SPEC.md) _(Coming Soon)_

### 🤝 Contributing

This repository contains the stable production version (v1.0.15).  
A2A development will happen in a separate branch to preserve stability.

### 📄 License

Enterprise License - Internal Use Only

---

**Status**: ✅ Production Ready  
**Last Updated**: January 6, 2026  
**Maintainer**: SCB Development Team
