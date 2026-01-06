sap.ui.define([
    "./BaseController",
    "sap/ui/model/json/JSONModel"
], function (BaseController, JSONModel) {
    "use strict";

    return BaseController.extend("com.earningsai.controller.Chat", {

        onInit: function () {
            console.log("💬 Chat controller - SIMPLE HTML INPUT - FINAL!");

            // Create simple file input dynamically
            this._fileInput = document.createElement("input");
            this._fileInput.type = "file";
            this._fileInput.accept = ".pdf,.xlsx,.xls,.docx,.doc,.txt";
            this._fileInput.style.display = "none";
            this._fileInput.addEventListener("change", this._handleFileSelect.bind(this));
            document.body.appendChild(this._fileInput);

            console.log("✅ File input created and attached to body");

            // Scroll to bottom on initial load
            this.getView().addEventDelegate({
                onAfterRendering: function () {
                    this._scrollToBottom();
                }.bind(this)
            });
        },

        _handleFileSelect: function(oEvent) {
            console.log("📁 File selected!", oEvent);
            var oFile = oEvent.target.files[0];
            if (oFile) {
                console.log("File:", oFile.name, oFile.size, "bytes");
                this._uploadFile(oFile);
            }
        },

        onMessageChange: function () {
            // Handle live change if needed (e.g., typing indicators)
        },

        onSendMessage: function () {
            var oModel = this.getModel("app");
            var sMessage = oModel.getProperty("/currentMessage");

            if (!sMessage || !sMessage.trim()) {
                return;
            }

            // CRITICAL FIX: Check if there's a pending file upload awaiting choice
            if (this._pendingFile) {
                console.log("Pending file detected:", this._pendingFile.name);
                var sMessageLower = sMessage.toLowerCase().trim();
                var storageChoice = null;

                console.log("User input:", sMessage, "| Lowercase:", sMessageLower);

                // Map user text to storage choice - simplified and more robust
                if (sMessageLower === "1" || sMessageLower === "session" ||
                    sMessageLower === "session only" || sMessageLower.indexOf("session") === 0) {
                    storageChoice = "session_only";
                    console.log("Detected choice: session_only");
                } else if (sMessageLower === "2" || sMessageLower === "embeddings" ||
                           sMessageLower === "embedding" || sMessageLower === "permanent" ||
                           sMessageLower.indexOf("embedding") === 0) {
                    storageChoice = "create_embeddings";
                    console.log("Detected choice: create_embeddings");
                }

                if (storageChoice) {
                    console.log("Processing upload with choice:", storageChoice);

                    // Clear input
                    oModel.setProperty("/currentMessage", "");

                    // Add user's choice message
                    var aMessages = oModel.getProperty("/messages");
                    var choiceLabel = storageChoice === "session_only" ? "Session Only (Option 1)" : "Permanent Storage (Option 2)";
                    aMessages.push({
                        type: "user",
                        content: "<p>✓ Selected: <strong>" + choiceLabel + "</strong></p>",
                        timestamp: new Date().toLocaleTimeString(),
                        status: "complete"
                    });
                    oModel.setProperty("/messages", aMessages);
                    this._scrollToBottom();

                    // Perform upload with detected choice
                    this._performUpload(this._pendingFile, storageChoice);
                    this._pendingFile = null; // Clear pending file
                    return;
                } else {
                    console.warn("No valid choice detected from input:", sMessage);
                }
            }

            // Add user message to chat
            var aMessages = oModel.getProperty("/messages");
            aMessages.push({
                type: "user",
                content: "<p>" + this._escapeHtml(sMessage) + "</p>",
                timestamp: new Date().toLocaleTimeString(),
                status: "complete"
            });
            oModel.setProperty("/messages", aMessages);

            // Clear input
            oModel.setProperty("/currentMessage", "");

            // Scroll to bottom
            this._scrollToBottom();

            // Add agent "processing" message
            aMessages.push({
                type: "agent",
                agentName: "EarningsAI Assistant",
                agentType: "supervisor",
                content: "<p>🔍 Processing your request...</p>",
                timestamp: new Date().toLocaleTimeString(),
                status: "processing"
            });
            oModel.setProperty("/messages", aMessages);
            oModel.setProperty("/isProcessing", true);
            this._scrollToBottom();

            // Get or create session ID
            var sessionId = oModel.getProperty("/sessionId");
            if (!sessionId) {
                sessionId = this._generateSessionId();
                oModel.setProperty("/sessionId", sessionId);
            }

            console.log("Sending chat message with sessionId:", sessionId);

            // Call backend API - AGENTIC ENDPOINT
            fetch("/api/chat/agentic", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    message: sMessage,
                    session_id: sessionId
                }),
                credentials: "same-origin"
            })
            .then(function(response) {
                if (!response.ok) {
                    throw new Error("Chat request failed with status: " + response.status);
                }
                return response.json();
            })
            .then(function(oData) {
                this._handleChatResponse(oData, sMessage);
            }.bind(this))
            .catch(function(oError) {
                this._handleChatError(oError);
            }.bind(this));
        },

        _handleChatResponse: function(oResponse, sOriginalMessage) {
            var oModel = this.getModel("app");
            var aMessages = oModel.getProperty("/messages");

            // Remove processing message
            if (aMessages.length > 0 && aMessages[aMessages.length - 1].status === "processing") {
                aMessages.pop();
            }

            // Add agent response
            var sContent = oResponse.result || "No response received from the system.";

            // Extract metadata from agentic response
            var oMetadata = oResponse.metadata || {};

            // Store agent metadata in model for Context panel
            if (oMetadata.agents_used) {
                oModel.setProperty("/lastAgentsUsed", oMetadata.agents_used);
                oModel.setProperty("/agentCount", oMetadata.agents_used.length);
            }
            if (oMetadata.confidence_score !== undefined) {
                oModel.setProperty("/lastConfidenceScore", oMetadata.confidence_score);
            }
            if (oMetadata.sources) {
                oModel.setProperty("/lastSources", oMetadata.sources);
                oModel.setProperty("/sourceCount", oMetadata.sources.length);
            }
            if (oMetadata.processing_time_ms) {
                oModel.setProperty("/lastProcessingTime", oMetadata.processing_time_ms);
            }
            if (oMetadata.analysis_types) {
                oModel.setProperty("/lastAnalysisTypes", oMetadata.analysis_types);
            }

            aMessages.push({
                type: "agent",
                agentName: "EarningsAI Assistant",
                agentType: "supervisor",
                content: sContent,
                timestamp: new Date().toLocaleTimeString(),
                status: "complete",
                metadata: oMetadata // Store full metadata with message
            });

            oModel.setProperty("/messages", aMessages);
            oModel.setProperty("/isProcessing", false);
            this._scrollToBottom();

            // Log agent activity for debugging
            if (oMetadata.agents_used) {
                console.log("🤖 Agents Used:", oMetadata.agents_used.join(" → "));
                console.log("📊 Confidence:", oMetadata.confidence_score);
                console.log("⏱️ Processing Time:", oMetadata.processing_time_ms + "ms");
            }
        },

        _handleChatError: function(oError) {
            var oModel = this.getModel("app");
            var aMessages = oModel.getProperty("/messages");

            // Remove processing message
            if (aMessages.length > 0 && aMessages[aMessages.length - 1].status === "processing") {
                aMessages.pop();
            }

            // Add error message
            aMessages.push({
                type: "agent",
                agentName: "EarningsAI Assistant",
                agentType: "supervisor",
                content: "<p>❌ <strong>Error processing your request</strong></p><p>" +
                        this._escapeHtml(oError.message || "Network error occurred") + "</p>",
                timestamp: new Date().toLocaleTimeString(),
                status: "error"
            });

            oModel.setProperty("/messages", aMessages);
            oModel.setProperty("/isProcessing", false);
            this._scrollToBottom();

            this.showMessageToast("❌ Chat error: " + oError.message, "Error");
        },

        onAttachFile: function () {
            console.log("📎 onAttachFile called!");
            if (this._fileInput) {
                console.log("✅ Triggering file input click...");
                this._fileInput.click();
            } else {
                console.error("❌ File input not initialized!");
            }
        },

        onSuggestionPress: function (oEvent) {
            console.log("💡 Suggestion clicked!");
            var sSuggestionText = oEvent.getSource().getTitle();
            console.log("Suggestion text:", sSuggestionText);

            // Check if it's the upload suggestion
            if (sSuggestionText && sSuggestionText.toLowerCase().indexOf("upload") >= 0) {
                // Trigger file upload
                this.onAttachFile();
            } else {
                // Set the suggestion as the current message
                var oModel = this.getModel("app");
                oModel.setProperty("/currentMessage", sSuggestionText);
            }
        },

        _uploadFile: function (oFile) {
            // NEW: Conversational approach - ask in chat (Phase 2)
            var oModel = this.getModel("app");
            var aMessages = oModel.getProperty("/messages");

            // Store the file temporarily for later upload
            this._pendingFile = oFile;

            // Add Document Manager agent message asking for preference (text-only, no buttons)
            var sContent = "<div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 20px; border-radius: 10px; color: white; margin: 10px 0;'>" +
                          "<p style='margin: 0 0 10px 0;'><strong>📄 Document Detected</strong></p>" +
                          "<p style='margin: 0 0 5px 0; font-size: 16px;'><strong>" + this._escapeHtml(oFile.name) + "</strong></p>" +
                          "<p style='margin: 0 0 15px 0; opacity: 0.9;'>Size: " + this._formatFileSize(oFile.size) + "</p>" +
                          "<hr style='border: 0; border-top: 1px solid rgba(255,255,255,0.3); margin: 15px 0;'/>" +
                          "<p style='margin: 15px 0 10px 0; font-size: 15px;'><strong>🤖 How would you like to use this document?</strong></p>" +
                          "<div style='background: rgba(255,255,255,0.15); padding: 15px; border-radius: 8px; margin: 15px 0;'>" +
                          "<p style='margin: 0 0 10px 0; font-size: 18px;'><strong>Please type one of the following:</strong></p>" +
                          "<p style='margin: 10px 0; padding: 10px; background: #FFA500; border-radius: 5px; font-size: 16px;'>" +
                          "<strong>1</strong> or <strong>session</strong> - 🟡 Session Only (Quick Analysis)</p>" +
                          "<p style='margin: 10px 0; padding: 10px; background: #4CAF50; border-radius: 5px; font-size: 16px;'>" +
                          "<strong>2</strong> or <strong>embeddings</strong> - 🟢 Permanent Storage</p>" +
                          "</div>" +
                          "<div style='background: rgba(0,0,0,0.2); padding: 12px; border-radius: 8px; margin-top: 15px; font-size: 13px;'>" +
                          "<p style='margin: 0 0 8px 0;'><strong>Option 1 - Session Only:</strong><br/>" +
                          "Quick analysis, document available only in this session</p>" +
                          "<p style='margin: 0;'><strong>Option 2 - Permanent Storage:</strong><br/>" +
                          "Creates embeddings, stored in vector database, searchable across all sessions</p>" +
                          "</div>" +
                          "</div>";

            aMessages.push({
                type: "agent",
                agentName: "Document Manager",
                agentType: "document",
                content: sContent,
                timestamp: new Date().toLocaleTimeString(),
                status: "awaiting_choice"
            });

            oModel.setProperty("/messages", aMessages);
            this._scrollToBottom();
        },

        _performUpload: function (oFile, storageType) {
            var oModel = this.getModel("app");
            var aMessages = oModel.getProperty("/messages");

            // Remove the "awaiting_choice" message
            if (aMessages.length > 0 && aMessages[aMessages.length - 1].status === "awaiting_choice") {
                aMessages.pop();
            }

            // Get or create session ID
            var sessionId = oModel.getProperty("/sessionId");
            if (!sessionId) {
                sessionId = this._generateSessionId();
                oModel.setProperty("/sessionId", sessionId);
            }

            // Add "uploading" message to chat
            var storageTypeLabel = storageType === "session_only" ? "🟡 Session-only" : "🟢 Permanent with embeddings";
            aMessages.push({
                type: "agent",
                agentName: "System",
                agentType: "system",
                content: "<p>📤 Uploading <strong>" + this._escapeHtml(oFile.name) + "</strong> (" + this._formatFileSize(oFile.size) + ")</p>" +
                         "<p><em>Storage: " + storageTypeLabel + "</em></p>",
                timestamp: new Date().toLocaleTimeString(),
                status: "processing"
            });
            oModel.setProperty("/messages", aMessages);
            oModel.setProperty("/isUploading", true);
            this._scrollToBottom();

            console.log("Uploading file with sessionId:", sessionId, "storage_type:", storageType);

            // Create FormData
            var oFormData = new FormData();
            oFormData.append("file", oFile);
            oFormData.append("storage_type", storageType);
            oFormData.append("session_id", sessionId);

            // Upload using Fetch API
            fetch("/api/upload", {
                method: "POST",
                body: oFormData,
                credentials: "same-origin" // Include cookies for authentication
            })
            .then(function(response) {
                if (!response.ok) {
                    throw new Error("Upload failed with status: " + response.status);
                }
                return response.json();
            }.bind(this))
            .then(function(oData) {
                this._handleUploadSuccess(oData, oFile.name);
            }.bind(this))
            .catch(function(oError) {
                this._handleUploadError(oError);
            }.bind(this))
            .finally(function() {
                // Clear the file input
                if (this._fileInput) {
                    this._fileInput.value = "";
                }
            }.bind(this));
        },

        _handleUploadSuccess: function (oResponse) {
            var oModel = this.getModel("app");
            var aMessages = oModel.getProperty("/messages");

            // Remove the "uploading" message
            if (aMessages.length > 0 && aMessages[aMessages.length - 1].status === "processing") {
                aMessages.pop();
            }

            if (oResponse.success) {
                // Success - add confirmation message
                var sContent = "<p>✅ <strong>File uploaded successfully!</strong></p>" +
                              "<p><strong>File:</strong> " + this._escapeHtml(oResponse.filename) + "</p>" +
                              "<p><strong>Size:</strong> " + this._formatFileSize(oResponse.file_size) + "</p>" +
                              "<p><strong>Type:</strong> " + oResponse.file_type + "</p>";

                // Add document ID or session ID based on storage type
                if (oResponse.storage_type === "session_only") {
                    sContent += "<p><strong>Storage:</strong> <span style='color: #FFA500;'>🟡 Session Only</span></p>" +
                               "<p><strong>Session ID:</strong> <code>" + oResponse.session_id + "</code></p>";
                } else if (oResponse.doc_id) {
                    sContent += "<p><strong>Storage:</strong> <span style='color: #4CAF50;'>🟢 Embedded</span></p>" +
                               "<p><strong>Document ID:</strong> <code>" + oResponse.doc_id + "</code></p>";
                }

                sContent += "<p style='color: #2196F3;'><em>" + oResponse.message + "</em></p>";

                aMessages.push({
                    type: "agent",
                    agentName: "Document Manager",
                    agentType: "document",
                    content: sContent,
                    timestamp: new Date().toLocaleTimeString(),
                    status: "complete",
                    metadata: {
                        doc_id: oResponse.doc_id,
                        session_id: oResponse.session_id,
                        storage_type: oResponse.storage_type,
                        filename: oResponse.filename
                    }
                });

                // CRITICAL FIX: Update model's sessionId with the one from backend
                // This ensures subsequent chat messages use the same session_id as the uploaded document
                if (oResponse.session_id) {
                    oModel.setProperty("/sessionId", oResponse.session_id);
                    console.log("Updated sessionId to:", oResponse.session_id);
                }

                // Add document to active documents (NEW - Phase 1)
                var aActiveDocuments = oModel.getProperty("/activeDocuments") || [];
                aActiveDocuments.push({
                    doc_id: oResponse.doc_id || null,
                    session_id: oResponse.session_id || null,
                    name: oResponse.filename,
                    type: oResponse.file_type,
                    size: oResponse.file_size,
                    status: oResponse.status,
                    storage_type: oResponse.storage_type || "embedded"  // "session_only" or "embedded"
                });
                oModel.setProperty("/activeDocuments", aActiveDocuments);

                this.showMessageToast("✅ File uploaded: " + oResponse.filename);
            } else {
                // Error in response
                var sErrorMsg = oResponse.message || "Upload failed";
                aMessages.push({
                    type: "agent",
                    agentName: "System",
                    agentType: "system",
                    content: "<p>❌ <strong>Upload failed</strong></p><p>" + this._escapeHtml(sErrorMsg) + "</p>",
                    timestamp: new Date().toLocaleTimeString(),
                    status: "error"
                });
                this.showMessageToast("❌ " + sErrorMsg, "Error");
            }

            oModel.setProperty("/messages", aMessages);
            oModel.setProperty("/isUploading", false);
            this._scrollToBottom();
        },

        _handleUploadError: function (oError) {
            var oModel = this.getModel("app");
            var aMessages = oModel.getProperty("/messages");

            // Remove the "uploading" message
            if (aMessages.length > 0 && aMessages[aMessages.length - 1].status === "processing") {
                aMessages.pop();
            }

            // Add error message
            aMessages.push({
                type: "agent",
                agentName: "System",
                agentType: "system",
                content: "<p>❌ <strong>Upload error</strong></p><p>" + this._escapeHtml(oError.message || "Network error occurred") + "</p>",
                timestamp: new Date().toLocaleTimeString(),
                status: "error"
            });

            oModel.setProperty("/messages", aMessages);
            oModel.setProperty("/isUploading", false);
            this._scrollToBottom();

            this.showMessageToast("❌ Upload failed: " + oError.message, "Error");
        },

        _formatFileSize: function (bytes) {
            if (bytes === 0) return '0 Bytes';
            var k = 1024;
            var sizes = ['Bytes', 'KB', 'MB', 'GB'];
            var i = Math.floor(Math.log(bytes) / Math.log(k));
            return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
        },

        _generateSessionId: function () {
            // Generate a simple session ID (UUID v4 style)
            return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
                var r = Math.random() * 16 | 0,
                    v = c === 'x' ? r : (r & 0x3 | 0x8);
                return v.toString(16);
            });
        },

        onVoiceInput: function () {
            this.showMessageToast("Voice input - future enhancement");
        },

        _scrollToBottom: function () {
            var oScrollContainer = this.byId("messageContainer");
            if (oScrollContainer) {
                setTimeout(function () {
                    var oDomRef = oScrollContainer.getDomRef();
                    if (oDomRef) {
                        oDomRef.scrollTop = oDomRef.scrollHeight;
                    }
                }, 100);
            }
        },

        _escapeHtml: function (text) {
            var map = {
                '&': '&amp;',
                '<': '&lt;',
                '>': '&gt;',
                '"': '&quot;',
                "'": '&#039;'
            };
            return text.replace(/[&<>"']/g, function (m) { return map[m]; });
        }
    });
});
