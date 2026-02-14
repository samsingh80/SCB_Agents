sap.ui.define([
    "./BaseController",
    "sap/ui/model/json/JSONModel"
], function (BaseController, JSONModel) {
    "use strict";

    return BaseController.extend("com.earningsai.controller.Chat", {

        onInit: function () {
            console.log("💬 Chat controller - HTTP STREAMING - v1.0.148 - CONSOLIDATED PROGRESS");

            // Create simple file input dynamically
            this._fileInput = document.createElement("input");
            this._fileInput.type = "file";
            this._fileInput.accept = ".pdf,.xlsx,.xls,.docx,.doc,.txt";
            this._fileInput.style.display = "none";
            this._fileInput.addEventListener("change", this._handleFileSelect.bind(this));
            document.body.appendChild(this._fileInput);

            console.log("✅ File input created and attached to body");

            // Track active progress message for consolidation
            this._activeProgressMessageIndex = null;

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
            console.log("🔵 onSendMessage called");
            var oModel = this.getModel("app");
            var sMessage = oModel.getProperty("/currentMessage");

            console.log("📝 Message:", sMessage);
            console.log("🔍 _pendingConsent:", this._pendingConsent);
            console.log("📁 _pendingFile:", this._pendingFile);

            if (!sMessage || !sMessage.trim()) {
                console.log("⚠️ Empty message, returning");
                return;
            }

            // Check for pending consent response (v1.0.105 - 3 options)
            if (this._pendingConsent) {
                console.log("🟢 CONSENT PATH: Pending consent detected!");
                console.log("🟢 Consent ID:", this._pendingConsent.consent_id);
                console.log("🟢 User input:", sMessage);
                
                var sMessageLower = sMessage.toLowerCase().trim();
                console.log("🟢 Lowercase input:", sMessageLower);
                
                var consentChoice = null;

                // Map user input to consent choice (3 options)
                if (sMessageLower === "1" || sMessageLower === "approve" || 
                    sMessageLower.indexOf("approve") === 0) {
                    consentChoice = "approve_anyway";
                    console.log("🟢 Matched: approve_anyway");
                } else if (sMessageLower === "2" || sMessageLower === "reject" ||
                           sMessageLower.indexOf("reject") === 0) {
                    consentChoice = "reject";
                    console.log("🟢 Matched: reject");
                } else if (sMessageLower === "3" || sMessageLower === "local ai" ||
                           sMessageLower === "local_ai" || sMessageLower === "localai" ||
                           sMessageLower.indexOf("local") === 0) {
                    consentChoice = "local_ai";
                    console.log("🟢 Matched: local_ai");
                } else {
                    console.log("🔴 NO MATCH for consent choice!");
                }

                if (consentChoice) {
                    console.log("✅ Consent choice detected:", consentChoice);
                    console.log("✅ Calling _submitConsentResponse with:", {
                        consent_id: this._pendingConsent.consent_id,
                        choice: consentChoice,
                        stream_id: this._currentStreamId
                    });

                    // Clear input
                    oModel.setProperty("/currentMessage", "");

                    // Add user's choice message
                    var aMessages = oModel.getProperty("/messages");
                    var choiceLabel = consentChoice === "approve_anyway" ? "Approve Anyway (Option 1)" : 
                                    consentChoice === "reject" ? "Reject (Option 2)" :
                                    "Use Local AI (Option 3)";
                    aMessages.push({
                        type: "user",
                        content: "<p>✓ Selected: <strong>" + choiceLabel + "</strong></p>",
                        timestamp: new Date().toLocaleTimeString(),
                        status: "complete"
                    });
                    oModel.setProperty("/messages", aMessages);
                    this._scrollToBottom();

                    // Submit consent via existing endpoint
                    console.log("📤 About to call _submitConsentResponse...");
                    this._submitConsentResponse(this._pendingConsent.consent_id, consentChoice, "");
                    console.log("✅ _submitConsentResponse called, clearing _pendingConsent");
                    this._pendingConsent = null;
                    return;
                } else {
                    console.warn("🔴 No valid consent choice detected from input:", sMessage);
                }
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

            // Generate stream_id
            var streamId = this._generateStreamId();
            console.log("Generated stream_id for HTTP streaming:", streamId);
            
            // CRITICAL: Store stream_id for consent response
            this._currentStreamId = streamId;
            console.log("✅ Stored stream_id in this._currentStreamId:", this._currentStreamId);

            // Create FormData
            var oFormData = new FormData();
            oFormData.append("file", oFile);
            oFormData.append("storage_type", storageType);
            oFormData.append("session_id", sessionId);
            oFormData.append("stream_id", streamId);

            // Upload using Fetch API with streaming response
            fetch("/api/upload", {
                method: "POST",
                body: oFormData,
                credentials: "same-origin"
            })
            .then(function(response) {
                if (!response.ok) {
                    throw new Error("Upload failed with status: " + response.status);
                }
                
                // Get the readable stream
                var reader = response.body.getReader();
                var decoder = new TextDecoder();
                var buffer = "";
                
                // Process stream chunks
                var processChunk = function() {
                    return reader.read().then(function(result) {
                        if (result.done) {
                            console.log("✓ Stream complete");
                            // Clean up
                            oModel.setProperty("/isUploading", false);
                            return;
                        }
                        
                        // Decode chunk and add to buffer
                        buffer += decoder.decode(result.value, {stream: true});
                        
                        // Process complete lines (NDJSON format)
                        var lines = buffer.split('\n');
                        buffer = lines.pop(); // Keep incomplete line in buffer
                        
                        lines.forEach(function(line) {
                            if (line.trim()) {
                                try {
                                    // Strip SSE "data: " prefix if present
                                    var jsonLine = line.trim();
                                    if (jsonLine.startsWith('data: ')) {
                                        jsonLine = jsonLine.substring(6); // Remove "data: " prefix
                                    }
                                    var event = JSON.parse(jsonLine);
                                    console.log("📥 Stream event:", event);
                                    this._handleProgressEvent(event);
                                } catch (e) {
                                    console.error("Error parsing stream chunk:", e);
                                }
                            }
                        }.bind(this));
                        
                        // Read next chunk
                        return processChunk();
                    }.bind(this));
                }.bind(this);
                
                // Start processing
                return processChunk();
                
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

        _handleProgressEvent: function(event) {
            console.log("📥 Progress event received:", event.type, event);
            
            var oModel = this.getModel("app");
            var aMessages = oModel.getProperty("/messages");

            // Handle user consent required events - CHAT-BASED (v1.0.91)
            if (event.type === "user_consent_required") {
                console.log("🔔 User consent required:", event.consent_id);
                console.log("🔔 Current stream_id:", this._currentStreamId);
                this._showConsentInChat(event);
                return;
            } else if (event.type === "user_consent_received") {
                console.log("✅ User consent received:", event.user_choice);
                this._addAgentMessage("✅ Response received, processing...", "System");
                return;
            } else if (event.type === "user_consent_timeout") {
                console.log("⏱️ User consent timeout");
                this._addAgentMessage("⏱️ " + event.message, "System");
                return;
            }

            // NEW: Consolidated progress message handling for agent_activity and stage_progress
            if (event.type === "agent_activity" || event.type === "stage_progress") {
                this._handleConsolidatedProgress(event);
                return;
            }

            // Handle legacy agent_message events - add to chat
            if (event.type === "agent_message") {
                console.log("💬 Agent message:", event.agent, "-", event.message);
                
                // Check if this is a terminal event (has stage: 'final' or 'error')
                var isTerminal = (event.stage === "final" || event.stage === "error");
                
                // Add message to chat
                aMessages.push({
                    type: "agent",
                    agentName: event.agent || "System",
                    agentType: "a2a",
                    content: "<p>" + event.message + "</p>",
                    timestamp: new Date().toLocaleTimeString(),
                    status: "complete"
                });
                
                oModel.setProperty("/messages", aMessages);
                this._scrollToBottom();

                // If this is a terminal event, clean up
                if (isTerminal) {
                    console.log("🏁 Terminal event detected, cleaning up");
                    oModel.setProperty("/isUploading", false);
                    
                    // Remove "uploading" message if still there
                    if (aMessages.length > 1 && aMessages[aMessages.length - 2].status === "processing" &&
                        aMessages[aMessages.length - 2].content.indexOf("Uploading") > -1) {
                        aMessages.splice(aMessages.length - 2, 1);
                        oModel.setProperty("/messages", aMessages);
                    }
                }
            }
        },

        _handleConsolidatedProgress: function(event) {
            console.log("🔄 Consolidated progress:", event.type, event);
            
            var oModel = this.getModel("app");
            var aMessages = oModel.getProperty("/messages");
            var hasActiveProgress = (this._activeProgressMessageIndex !== null);
            var progressMessage = hasActiveProgress ? aMessages[this._activeProgressMessageIndex] : null;
            
            // Format the new progress line
            var newLine = this._formatProgressLine(event);
            
            // Check if this is a terminal event (v1.0.155 - check event.stage for proper detection)
            var isTerminal = (event.stage === "final" || event.stage === "error" || event.stage === "rejected" ||
                            event.status === "complete" || event.status === "error" || event.status === "rejected");
            
            if (!hasActiveProgress) {
                // Create initial consolidated progress message
                console.log("📝 Creating new consolidated progress message");
                aMessages.push({
                    type: "agent",
                    agentName: "Processing Status",
                    agentType: "progress_live",
                    content: "<div style='font-family: monospace; background: #f5f5f5; padding: 10px; border-radius: 5px;'>" + newLine + "</div>",
                    timestamp: new Date().toLocaleTimeString(),
                    status: isTerminal ? (event.status || "complete") : "processing"
                });
                this._activeProgressMessageIndex = aMessages.length - 1;
                console.log("✅ Progress message created at index:", this._activeProgressMessageIndex);
            } else {
                // Append to existing progress message
                console.log("📝 Appending to existing progress message at index:", this._activeProgressMessageIndex);
                
                // Extract content div and append new line
                var currentContent = progressMessage.content;
                var insertPosition = currentContent.lastIndexOf("</div>");
                progressMessage.content = currentContent.substring(0, insertPosition) + newLine + "</div>";
                
                console.log("✅ Progress line appended");
            }
            
            // Handle terminal events (v1.0.155 - properly update status field)
            if (isTerminal && hasActiveProgress) {
                console.log("🏁 Terminal event, finalizing progress message");
                // v1.0.155: Properly set status based on event.status or event.stage
                var finalStatus = "complete";
                if (event.status === "error" || event.stage === "error") {
                    finalStatus = "error";
                } else if (event.status === "rejected" || event.stage === "rejected") {
                    finalStatus = "rejected";
                }
                progressMessage.status = finalStatus;
                console.log("✅ Final status set to:", finalStatus);
                
                this._activeProgressMessageIndex = null;
                oModel.setProperty("/isUploading", false);
                
                // Remove "uploading" message if still there
                if (aMessages.length > 1 && aMessages[aMessages.length - 2].status === "processing" &&
                    aMessages[aMessages.length - 2].content.indexOf("Uploading") > -1) {
                    aMessages.splice(aMessages.length - 2, 1);
                    // Adjust active progress index if needed
                    if (this._activeProgressMessageIndex !== null && this._activeProgressMessageIndex > aMessages.length - 2) {
                        this._activeProgressMessageIndex--;
                    }
                }
            }
            
            oModel.setProperty("/messages", aMessages);
            this._scrollToBottom();
        },

        _formatProgressLine: function(event) {
            var icon = this._getProgressIcon(event);
            var message = event.message || "";
            var agentName = event.agent || (event.type === "stage_progress" ? "System" : "Agent");
            
            // Add special formatting for terminal events
            if (event.status === "complete" || event.status === "error" || event.status === "rejected") {
                return "<p style='margin: 5px 0; font-weight: bold; color: " + 
                       (event.status === "complete" ? "#2b7d2b" : "#d32f2f") + ";'>" + 
                       icon + " <strong>" + agentName + ":</strong> " + message + "</p>";
            }
            
            return "<p style='margin: 5px 0;'>" + icon + " <strong>" + agentName + ":</strong> " + message + "</p>";
        },

        _getProgressIcon: function(event) {
            if (event.status === "complete") {
                return "✅";
            } else if (event.status === "error") {
                return "❌";
            } else if (event.status === "rejected") {
                return "⚠️";
            }
            
            var message = event.message || "";
            if (message.indexOf("Decision:") > -1 || message.indexOf("APPROVED") > -1) {
                return "✅";
            } else if (message.indexOf("REJECTED") > -1) {
                return "🚫";
            } else if (message.indexOf("Analyzing") > -1 || message.indexOf("processing") > -1) {
                return "🔍";
            } else if (message.indexOf("Extracting") > -1 || message.indexOf("Reading") > -1) {
                return "📄";
            } else if (event.type === "stage_progress") {
                return "📊";
            }
            
            return "🤖";
        },


        _showConsentInChat: function(data) {
            console.log("🔵 _showConsentInChat called with data:", data);
            
            // Store consent details for processing (v1.0.105 - 3 options)
            this._pendingConsent = {
                consent_id: data.consent_id,
                message: data.message,
                options: data.options
            };
            
            console.log("✅ _pendingConsent set:", this._pendingConsent);
            console.log("✅ Current stream_id:", this._currentStreamId);

            var oModel = this.getModel("app");
            var aMessages = oModel.getProperty("/messages");

            // Add consent request to chat with 3 options
            var sContent = "<div style='background: linear-gradient(135deg, #FF6B6B 0%, #C92A2A 100%); padding: 20px; border-radius: 10px; color: white; margin: 10px 0;'>" +
                          "<p style='margin: 0 0 10px 0;'><strong>⚠️ Copyright Detected - User Decision Required</strong></p>" +
                          "<p style='margin: 5px 0 15px 0; opacity: 0.9;'>" + this._escapeHtml(data.message || "Third-party copyright material detected in your document.") + "</p>" +
                          "<hr style='border: 0; border-top: 1px solid rgba(255,255,255,0.3); margin: 15px 0;'/>" +
                          "<p style='margin: 15px 0 10px 0; font-size: 15px;'><strong>🤖 Please choose how to proceed:</strong></p>" +
                          "<div style='background: rgba(255,255,255,0.15); padding: 15px; border-radius: 8px; margin: 15px 0;'>" +
                          "<p style='margin: 0 0 10px 0; font-size: 18px;'><strong>Type one of the following:</strong></p>" +
                          "<p style='margin: 10px 0; padding: 10px; background: #4CAF50; border-radius: 5px; font-size: 16px;'>" +
                          "<strong>1</strong> or <strong>approve</strong> - ✅ Approve Anyway (AI Core)</p>" +
                          "<p style='margin: 10px 0; padding: 10px; background: #F44336; border-radius: 5px; font-size: 16px;'>" +
                          "<strong>2</strong> or <strong>reject</strong> - ❌ Reject Document</p>" +
                          "<p style='margin: 10px 0; padding: 10px; background: #2196F3; border-radius: 5px; font-size: 16px;'>" +
                          "<strong>3</strong> or <strong>local ai</strong> - 🔒 Use Local AI (Ollama)</p>" +
                          "</div>" +
                          "<div style='background: rgba(0,0,0,0.2); padding: 12px; border-radius: 8px; margin-top: 15px; font-size: 13px;'>" +
                          "<p style='margin: 0 0 8px 0;'><strong>Option 1 - Approve Anyway:</strong><br/>" +
                          "Process with AI Core despite copyright detection</p>" +
                          "<p style='margin: 8px 0;'><strong>Option 2 - Reject:</strong><br/>" +
                          "Cancel document processing</p>" +
                          "<p style='margin: 0;'><strong>Option 3 - Use Local AI:</strong><br/>" +
                          "Process with on-premise Ollama models for privacy</p>" +
                          "</div>" +
                          "</div>";

            aMessages.push({
                type: "agent",
                agentName: "GateKeeper Agent",
                agentType: "gatekeeper",
                content: sContent,
                timestamp: new Date().toLocaleTimeString(),
                status: "awaiting_consent"
            });

            oModel.setProperty("/messages", aMessages);
            this._scrollToBottom();

            console.log("✅ Consent request displayed in chat with 3 options, awaiting user input");
        },

        _submitConsentResponse: function(consentId, userChoice, userReason) {
            console.log("🔵 _submitConsentResponse CALLED!");
            console.log("🔵 Parameters:", {
                consentId: consentId,
                userChoice: userChoice,
                userReason: userReason
            });
            console.log("🔵 this._currentStreamId:", this._currentStreamId);
            
            var that = this;

            // Show processing message
            this._addAgentMessage("📤 Submitting your response...", "System");

            // v1.0.116: Include stream_id to connect consent response to waiting upload stream
            var streamId = this._currentStreamId;
            if (!streamId) {
                console.error("🔴 ERROR: No stream_id available for consent response!");
                this._addAgentMessage("❌ Error: No active upload stream found", "System");
                return;
            }

            var requestPayload = {
                consent_id: consentId,
                user_choice: userChoice,
                user_reason: userReason || "",
                stream_id: streamId
            };

            console.log("📤 Submitting consent with payload:", requestPayload);
            console.log("📤 About to call fetch /consent/respond (separate route to avoid HTTP/2 queueing)...");

            // Create timeout promise
            var timeoutPromise = new Promise(function(resolve, reject) {
                setTimeout(function() {
                    reject(new Error("Request timeout after 10 seconds"));
                }, 10000);
            });

            // Race between fetch and timeout
            Promise.race([
                fetch("/consent/respond", {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify(requestPayload)
                }),
                timeoutPromise
            ])
            .then(function(response) {
                console.log("✅ Fetch response received, status:", response.status);
                console.log("✅ Response object:", response);
                console.log("✅ Response headers:", response.headers);

                if (response.status === 202 || response.status === 200) {
                    console.log("✅ Consent successfully accepted");
                    that._addAgentMessage("✅ Consent recorded, processing document...", "System");
                    return response.json().then(function(data) {
                        console.log("✅ Response data:", data);
                    });
                } else {
                    console.error("🔴 Unexpected status:", response.status);
                    return response.text().then(function(text) {
                        console.error("🔴 Response text:", text);
                        try {
                            var data = JSON.parse(text);
                            throw new Error(data.error || "Failed to submit consent");
                        } catch (e) {
                            throw new Error("Failed to submit consent: " + text);
                        }
                    });
                }
            })
            .catch(function(error) {
                console.error("🔴 Fetch CATCH block - error:", error);
                console.error("🔴 Error message:", error.message);
                console.error("🔴 Error stack:", error.stack);
                that._addAgentMessage("❌ Error: " + error.message, "System");
            });

            console.log("✅ Fetch call initiated, waiting for response...");
        },

        _addAgentMessage: function(message, agentName) {
            var oModel = this.getModel("app");
            var aMessages = oModel.getProperty("/messages");

            aMessages.push({
                type: "agent",
                agentName: agentName || "System",
                agentType: "system",
                content: "<p>" + message + "</p>",
                timestamp: new Date().toLocaleTimeString(),
                status: "complete"
            });

            oModel.setProperty("/messages", aMessages);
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

        _generateStreamId: function () {
            // Generate unique stream ID for progress tracking
            return 'stream-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);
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
