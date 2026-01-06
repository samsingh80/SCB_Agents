sap.ui.define([
    "sap/ui/core/UIComponent",
    "sap/ui/model/json/JSONModel",
    "sap/ui/Device"
], function (UIComponent, JSONModel, Device) {
    "use strict";

    return UIComponent.extend("com.earningsai.Component", {

        metadata: {
            manifest: "json"
        },

        /**
         * The component is initialized by UI5 automatically during the startup of the app and calls the init method once.
         * @public
         * @override
         */
        init: function () {
            // call the base component's init function
            UIComponent.prototype.init.apply(this, arguments);

            // enable routing
            this.getRouter().initialize();

            // set the device model
            this.setModel(new JSONModel(Device), "device");

            // set mock data model
            var oMockData = {
                user: {
                    name: "John Doe",
                    email: "john.doe@scb.com",
                    role: "Financial Analyst"
                },
                currentMessage: "",
                messages: [
                    {
                        type: "agent",
                        agentName: "EarningsAI Assistant",
                        agentType: "supervisor",
                        content: "<p>Welcome to <strong>EarningsAI Platform</strong>!</p><p>I'm your intelligent assistant for earnings analysis. I can help you:</p><ul><li>Upload and analyze earnings reports</li><li>Query financial data conversationally</li><li>Compare metrics across banks</li><li>Generate insights and trends</li></ul><p>To get started, you can:</p><ul><li>📤 Upload a document using the attach button</li><li>💬 Ask me a question about your documents</li><li>📊 Explore the document library</li></ul>",
                        timestamp: new Date().toLocaleTimeString(),
                        status: "complete",
                        suggestions: [
                            "Upload my first earnings document",
                            "Show me sample analysis",
                            "How do I compare two banks?"
                        ]
                    }
                ],
                documents: [
                    {
                        id: "doc-1",
                        name: "Standard_Chartered_Q1_2025_Earnings.pdf",
                        company: "Standard Chartered",
                        quarter: "Q1 2025",
                        date: "2025-01-15",
                        status: "Ready",
                        statusState: "Success",
                        fileType: "PDF",
                        pages: 127,
                        chunks: 1234,
                        icon: "sap-icon://pdf-attachment"
                    },
                    {
                        id: "doc-2",
                        name: "JPMorgan_Q1_2025_Supplement.xlsx",
                        company: "JP Morgan",
                        quarter: "Q1 2025",
                        date: "2025-01-14",
                        status: "Ready",
                        statusState: "Success",
                        fileType: "Excel",
                        sheets: 12,
                        chunks: 456,
                        icon: "sap-icon://excel-attachment"
                    },
                    {
                        id: "doc-3",
                        name: "Goldman_Sachs_Q4_2024_Transcript.pdf",
                        company: "Goldman Sachs",
                        quarter: "Q4 2024",
                        date: "2024-10-15",
                        status: "Ready",
                        statusState: "Success",
                        fileType: "PDF",
                        pages: 89,
                        chunks: 892,
                        icon: "sap-icon://pdf-attachment"
                    }
                ],
                agents: [
                    {
                        name: "Supervisor Agent",
                        type: "supervisor",
                        status: "active",
                        statusState: "Success",
                        tasks: 45,
                        avgTime: "2.3s",
                        successRate: 98,
                        icon: "sap-icon://lead"
                    },
                    {
                        name: "Financial Agent",
                        type: "financial",
                        status: "active",
                        statusState: "Success",
                        tasks: 127,
                        avgTime: "5.7s",
                        successRate: 94,
                        icon: "sap-icon://money-bills"
                    },
                    {
                        name: "RAG Agent",
                        type: "rag",
                        status: "active",
                        statusState: "Success",
                        tasks: 89,
                        avgTime: "1.2s",
                        successRate: 99,
                        icon: "sap-icon://search"
                    },
                    {
                        name: "Document Processing",
                        type: "document",
                        status: "active",
                        statusState: "Success",
                        tasks: 34,
                        avgTime: "12.4s",
                        successRate: 96,
                        icon: "sap-icon://document"
                    },
                    {
                        name: "Metadata Extraction",
                        type: "metadata",
                        status: "active",
                        statusState: "Success",
                        tasks: 56,
                        avgTime: "3.2s",
                        successRate: 97,
                        icon: "sap-icon://tags"
                    },
                    {
                        name: "Trend Analysis",
                        type: "trend",
                        status: "active",
                        statusState: "Warning",
                        tasks: 12,
                        avgTime: "8.1s",
                        successRate: 89,
                        icon: "sap-icon://line-chart"
                    },
                    {
                        name: "Comparative Analysis",
                        type: "comparative",
                        status: "active",
                        statusState: "Success",
                        tasks: 23,
                        avgTime: "6.5s",
                        successRate: 95,
                        icon: "sap-icon://compare"
                    },
                    {
                        name: "Report Generation",
                        type: "report",
                        status: "idle",
                        statusState: "None",
                        tasks: 8,
                        avgTime: "4.2s",
                        successRate: 92,
                        icon: "sap-icon://page"
                    },
                    {
                        name: "Validation Agent",
                        type: "validation",
                        status: "active",
                        statusState: "Success",
                        tasks: 67,
                        avgTime: "1.8s",
                        successRate: 100,
                        icon: "sap-icon://accept"
                    }
                ],
                activeDocuments: [],
                systemHealth: {
                    status: "operational",
                    message: "All Systems Operational",
                    messageType: "Success",
                    agentsActive: 8,
                    agentsTotal: 9,
                    tasksToday: 456,
                    avgResponseTime: "3.8s"
                },
                recentWorkflows: [
                    {
                        id: "WF-001234",
                        type: "Financial Query",
                        status: "Complete",
                        statusState: "Success",
                        duration: "12.4s",
                        timestamp: "10:23 AM"
                    },
                    {
                        id: "WF-001235",
                        type: "Document Upload",
                        status: "Processing",
                        statusState: "Warning",
                        duration: "32.1s",
                        timestamp: "10:22 AM"
                    },
                    {
                        id: "WF-001236",
                        type: "Comparative Analysis",
                        status: "Complete",
                        statusState: "Success",
                        duration: "8.7s",
                        timestamp: "10:20 AM"
                    },
                    {
                        id: "WF-001237",
                        type: "Trend Analysis",
                        status: "Failed",
                        statusState: "Error",
                        duration: "5.1s",
                        timestamp: "10:18 AM"
                    },
                    {
                        id: "WF-001238",
                        type: "Financial Query",
                        status: "Complete",
                        statusState: "Success",
                        duration: "15.3s",
                        timestamp: "10:15 AM"
                    }
                ],
                viewMode: "grid", // grid or list for documents
                isProcessing: false,
                isUploading: false
            };

            this.setModel(new JSONModel(oMockData), "app");
        },

        /**
         * This method can be called to determine whether the sapUiSizeCompact or sapUiSizeCozy
         * design mode class should be set, which influences the size appearance of some controls.
         * @public
         * @return {string} css class, either 'sapUiSizeCompact' or 'sapUiSizeCozy' - or an empty string if no css class should be set
         */
        getContentDensityClass: function () {
            if (this._sContentDensityClass === undefined) {
                // check whether FLP has already set the content density class; do nothing in this case
                if (document.body.classList.contains("sapUiSizeCozy") || document.body.classList.contains("sapUiSizeCompact")) {
                    this._sContentDensityClass = "";
                } else if (!Device.support.touch) { // apply "compact" mode if touch is not supported
                    this._sContentDensityClass = "sapUiSizeCompact";
                } else {
                    // "cozy" in case of touch support; default for most sap.m controls, but needed for desktop-first controls like sap.ui.table.Table
                    this._sContentDensityClass = "sapUiSizeCozy";
                }
            }
            return this._sContentDensityClass;
        }
    });
});
