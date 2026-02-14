sap.ui.define([
    "./BaseController",
    "sap/ui/model/json/JSONModel",
    "sap/m/MessageToast",
    "sap/m/MessageBox"
], function (BaseController, JSONModel, MessageToast, MessageBox) {
    "use strict";

    return BaseController.extend("com.earningsai.controller.AgentDirectory", {

        onInit: function () {
            // Initialize agent directory model
            const oModel = new JSONModel({
                agents: [],
                registryInfo: {
                    total_agents: 0,
                    active_agents: 0,
                    total_capabilities: 0
                }
            });
            this.getView().setModel(oModel, "agentDirectory");

            // Load agents on init
            this.loadAgents();
        },

        /**
         * Get capability description with icon
         */
        _getCapabilityDescription: function(capabilityName, agentId) {
            const descriptions = {
                // EarningsAI Ecosystem Agent
                "document_processing": {
                    icon: "sap-icon://document",
                    shortDesc: "Process PDF, Excel, text, and image documents with OCR and content extraction. Supports table extraction, image processing, and metadata.",
                    inputs: "document_url, document_type",
                    outputs: "document_id, extracted_text"
                },
                "vector_search": {
                    icon: "sap-icon://search",
                    shortDesc: "Semantic search across embedded financial documents using HANA vector database. Returns ranked results with similarity scores and metadata.",
                    inputs: "query, top_k",
                    outputs: "results, similarity_scores"
                },
                "excel_analysis": {
                    icon: "sap-icon://business-objects-experience",
                    shortDesc: "Analyze Excel data using Coda framework for financial insights including peer analysis, trend analysis, and variance detection.",
                    inputs: "excel_url, query",
                    outputs: "analysis_result, insights"
                },
                "dublin_core_metadata": {
                    icon: "sap-icon://tag",
                    shortDesc: "Extract and manage Dublin Core metadata for documents including title, creator, subject, and description fields.",
                    inputs: "document_url, operation",
                    outputs: "metadata"
                },
                // GateKeeper Agent
                "validate_document": {
                    icon: "sap-icon://validate",
                    shortDesc: "Complete document validation workflow: extracts metadata, scans for copyright, makes APPROVED/REJECTED/NEEDS_REVIEW decision with user prompts.",
                    inputs: "file_path, filename, file_type",
                    outputs: "validation_result, reasoning"
                },
                "check_copyright": {
                    icon: "sap-icon://status-critical",
                    shortDesc: "Quick copyright check without full validation. Returns copyright status and processing recommendation (AI Core vs Local Model).",
                    inputs: "file_path, filename",
                    outputs: "has_copyright, recommendation"
                },
                "extract_metadata": {
                    icon: "sap-icon://tag",
                    shortDesc: "Extract Dublin Core metadata without validation or copyright scanning. Use when you only need metadata for cataloging purposes.",
                    inputs: "file_path, filename, file_type",
                    outputs: "dublin_core_metadata"
                },
                "apply_override": {
                    icon: "sap-icon://permission",
                    shortDesc: "Apply user override to previous validation decision. Logs override reason and updates decision for audit trail and compliance.",
                    inputs: "document_id, user_choice",
                    outputs: "validation_result, user_override"
                },
                // Local AI Agent
                "process_document": {
                    icon: "sap-icon://shield",
                    shortDesc: "Process copyright-protected document with user consent using Ollama embeddings. Ensures on-premise processing for sensitive data.",
                    inputs: "file_path, consent_id, user_id",
                    outputs: "document_id, chunks_processed"
                },
                "search_local": {
                    icon: "sap-icon://locate-me",
                    shortDesc: "Search only locally-processed (Ollama) documents with on-premise embeddings. Maintains data residency for compliance requirements.",
                    inputs: "query, top_k",
                    outputs: "results, total_results"
                },
                "get_stats": {
                    icon: "sap-icon://chart-table-view",
                    shortDesc: "Get statistics on locally-processed documents including count, storage, and processing metrics for monitoring and reporting.",
                    inputs: "",
                    outputs: "stats"
                }
            };

            return descriptions[capabilityName] || {
                icon: "sap-icon://activities",
                shortDesc: "No description available",
                inputs: "",
                outputs: ""
            };
        },

        /**
         * Load agents from registry and transform for tree table
         */
        loadAgents: function (capability) {
            const oModel = this.getView().getModel("agentDirectory");
            
            // Show busy indicator
            this.getView().setBusy(true);

            // Build API URL
            let url = "/api/agents/list";
            if (capability) {
                url += `?capability=${encodeURIComponent(capability)}`;
            }

            // Fetch from backend
            fetch(url, {
                method: "GET",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "include"
            })
            .then(response => {
                if (!response.ok) {
                    throw new Error(`HTTP ${response.status}: ${response.statusText}`);
                }
                return response.json();
            })
            .then(data => {
                console.log("Agent directory data:", data);
                
                // Transform agent data for tree table with hierarchy
                const transformedAgents = (data.agents || []).map(agent => {
                    const card = agent.agentCard || {};
                    const capabilities = (card.capabilities || []).map(cap => {
                        const capDesc = this._getCapabilityDescription(cap.name, card.id);
                        return {
                            // Capability properties
                            id: `${card.id}_${cap.name}`,
                            name: cap.name,
                            display_name: cap.name.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' '),
                            description: capDesc.shortDesc,
                            icon: capDesc.icon,
                            inputs: capDesc.inputs,
                            outputs: capDesc.outputs,
                            // Mark as child node
                            isCapability: true,
                            parentId: card.id
                        };
                    });

                    // Return agent with children
                    return {
                        // Agent properties
                        id: card.id || 'unknown',
                        name: card.name || 'Unknown Agent',
                        version: card.version || '1.0.0',
                        description: card.description || 'No description available',
                        capability_count: (card.capabilities || []).length,
                        url: agent.url || '',
                        status: agent.status || 'active',
                        // Mark as parent node
                        isCapability: false,
                        // Children (capabilities)
                        children: capabilities,
                        // For tree table structure
                        __children: capabilities
                    };
                });
                
                console.log("Transformed agents for tree:", transformedAgents);
                
                // Update model with transformed data
                oModel.setProperty("/agents", transformedAgents);
                oModel.setProperty("/registryInfo", data.registry_info || {
                    total_agents: 0,
                    active_agents: 0,
                    total_capabilities: 0
                });

                this.getView().setBusy(false);
                
                if (data.agents && data.agents.length > 0) {
                    MessageToast.show(`Loaded ${data.agents.length} agent(s) from registry`);
                } else {
                    MessageToast.show("No agents registered in the registry");
                }
            })
            .catch(error => {
                console.error("Error loading agents:", error);
                this.getView().setBusy(false);
                MessageBox.error(
                    `Failed to load agents from registry: ${error.message}`,
                    {
                        title: "Registry Error",
                        actions: [MessageBox.Action.CLOSE]
                    }
                );
            });
        },

        /**
         * Navigate back to home
         */
        onNavBack: function () {
            this.getRouter().navTo("RouteHome");
        },

        /**
         * Refresh agent list
         */
        onRefresh: function () {
            MessageToast.show("Refreshing agent list...");
            this.loadAgents();
        },

        /**
         * Filter agents by capability
         */
        onFilterPress: function () {
            MessageBox.information(
                "Capability filtering will be implemented in a future release.",
                {
                    title: "Coming Soon",
                    actions: [MessageBox.Action.OK]
                }
            );
        },

        /**
         * Handle row selection - navigate to agent health for agents, show details for capabilities
         */
        onRowSelect: function (oEvent) {
            const oContext = oEvent.getParameter("rowContext");
            if (!oContext) {
                return;
            }
            
            const oData = oContext.getObject();
            console.log("Row selected:", oData);
            
            if (oData.isCapability) {
                // Capability clicked - show details
                this._showCapabilityDetails(oData);
            } else {
                // Agent clicked - navigate to Agent Health
                MessageToast.show(`Viewing health metrics for ${oData.name}`);
                this.getRouter().navTo("RouteAgents");
            }
        },

        /**
         * Show capability details dialog
         */
        _showCapabilityDetails: function (oCapability) {
            MessageBox.information(
                `<strong>${oCapability.display_name}</strong><br/><br/>` +
                `${oCapability.description}<br/><br/>` +
                `<strong>Inputs:</strong> ${oCapability.inputs || 'None'}<br/>` +
                `<strong>Outputs:</strong> ${oCapability.outputs || 'None'}`,
                {
                    title: "Capability Details",
                    contentWidth: "500px"
                }
            );
        }

    });
});