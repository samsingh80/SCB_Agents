sap.ui.define([
    "./BaseController",
    "sap/ui/model/Filter",
    "sap/ui/model/FilterOperator"
], function (BaseController, Filter, FilterOperator) {
    "use strict";

    return BaseController.extend("com.earningsai.controller.DocumentLibrary", {

        onInit: function () {
            // Load documents from backend
            this.loadDocuments();
        },

        loadDocuments: function () {
            var that = this;
            this.setBusy(true);

            // Get API base URL - use relative path
            var sUrl = "/api/documents";

            // Call backend API to get documents
            fetch(sUrl, {
                method: "GET",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "include"
            })
            .then(function (response) {
                if (!response.ok) {
                    throw new Error("Failed to load documents");
                }
                return response.json();
            })
            .then(function (data) {
                that.setBusy(false);

                if (data.success && data.documents) {
                    // Transform backend data to UI format
                    var aDocuments = data.documents.map(function (doc) {
                        return that._transformDocumentData(doc);
                    });

                    // Update app model if it exists
                    var oAppModel = that.getModel("app");
                    if (oAppModel) {
                        oAppModel.setProperty("/documents", aDocuments);
                        that.showMessageToast("Loaded " + aDocuments.length + " documents");
                    }
                } else {
                    that.showMessageToast("No documents found");
                }
            })
            .catch(function (error) {
                that.setBusy(false);
                that.showErrorMessage("Failed to load documents: " + error.message);
            });
        },

        _transformDocumentData: function (doc) {
            // Transform backend document data to UI format
            var fileType = doc.file_type || "";
            var icon = this._getFileIcon(fileType);
            var statusState = this._getStatusState(doc.status);

            // Parse filename to extract company/quarter (basic parsing)
            var name = doc.filename || "Unknown Document";
            var company = "Unknown";
            var quarter = "";

            // Try to extract company code from filename
            // Format: BANKCODE_Q1_2024.pdf or similar
            var filenameParts = name.split("_");
            if (filenameParts.length >= 2) {
                company = filenameParts[0];
                quarter = filenameParts[1] || "";
            }

            // Format date
            var date = "";
            if (doc.upload_date) {
                var uploadDate = new Date(doc.upload_date);
                date = uploadDate.toLocaleDateString();
            }

            return {
                id: doc.doc_id,
                name: name,
                company: company,
                quarter: quarter,
                date: date,
                icon: icon,
                status: doc.status,
                statusState: statusState,
                file_type: fileType,
                file_size: doc.file_size,
                upload_date: doc.upload_date,
                processed_date: doc.processed_date
            };
        },

        _getFileIcon: function (fileType) {
            switch (fileType.toLowerCase()) {
                case "pdf":
                    return "sap-icon://pdf-attachment";
                case "xlsx":
                case "xls":
                    return "sap-icon://excel-attachment";
                case "docx":
                case "doc":
                    return "sap-icon://doc-attachment";
                case "pptx":
                case "ppt":
                    return "sap-icon://ppt-attachment";
                default:
                    return "sap-icon://document";
            }
        },

        _getStatusState: function (status) {
            switch (status) {
                case "complete":
                    return "Success";
                case "processing":
                    return "Warning";
                case "error":
                    return "Error";
                case "uploaded":
                    return "Information";
                default:
                    return "None";
            }
        },

        onSearch: function (oEvent) {
            var sQuery = oEvent.getParameter("query") || oEvent.getParameter("newValue");
            var oModel = this.getModel("app");
            var aDocuments = oModel.getProperty("/documents");

            if (!sQuery) {
                // Reset to show all documents
                this.byId("documentGrid").getBinding("items").filter([]);
                this.byId("documentList").getBinding("items").filter([]);
                return;
            }

            // Filter documents by name, company, or quarter
            var aFilters = [
                new Filter("name", FilterOperator.Contains, sQuery),
                new Filter("company", FilterOperator.Contains, sQuery),
                new Filter("quarter", FilterOperator.Contains, sQuery)
            ];

            var oCombinedFilter = new Filter({
                filters: aFilters,
                and: false
            });

            this.byId("documentGrid").getBinding("items").filter(oCombinedFilter);
            this.byId("documentList").getBinding("items").filter(oCombinedFilter);
        },

        onFilterPress: function () {
            var that = this;

            // Create filter dialog if not exists
            if (!this._filterDialog) {
                this._filterDialog = new sap.m.Dialog({
                    title: "Filter Documents",
                    content: [
                        new sap.m.VBox({
                            items: [
                                new sap.m.Label({ text: "Status", class: "sapUiTinyMarginTop" }),
                                new sap.m.Select({
                                    id: "statusFilter",
                                    width: "100%",
                                    items: [
                                        new sap.ui.core.Item({ key: "all", text: "All" }),
                                        new sap.ui.core.Item({ key: "uploaded", text: "Uploaded" }),
                                        new sap.ui.core.Item({ key: "processing", text: "Processing" }),
                                        new sap.ui.core.Item({ key: "complete", text: "Complete" }),
                                        new sap.ui.core.Item({ key: "error", text: "Error" })
                                    ]
                                }),
                                new sap.m.Label({ text: "File Type", class: "sapUiSmallMarginTop" }),
                                new sap.m.Select({
                                    id: "typeFilter",
                                    width: "100%",
                                    items: [
                                        new sap.ui.core.Item({ key: "all", text: "All" }),
                                        new sap.ui.core.Item({ key: "pdf", text: "PDF" }),
                                        new sap.ui.core.Item({ key: "xlsx", text: "Excel" }),
                                        new sap.ui.core.Item({ key: "docx", text: "Word" })
                                    ]
                                })
                            ]
                        })
                    ],
                    beginButton: new sap.m.Button({
                        text: "Apply",
                        type: "Emphasized",
                        press: function () {
                            that._applyFilters();
                            that._filterDialog.close();
                        }
                    }),
                    endButton: new sap.m.Button({
                        text: "Clear",
                        press: function () {
                            sap.ui.getCore().byId("statusFilter").setSelectedKey("all");
                            sap.ui.getCore().byId("typeFilter").setSelectedKey("all");
                            that._applyFilters();
                            that._filterDialog.close();
                        }
                    })
                });
            }

            this._filterDialog.open();
        },

        _applyFilters: function () {
            var statusFilter = sap.ui.getCore().byId("statusFilter").getSelectedKey();
            var typeFilter = sap.ui.getCore().byId("typeFilter").getSelectedKey();

            var aFilters = [];

            if (statusFilter !== "all") {
                aFilters.push(new Filter("status", FilterOperator.EQ, statusFilter));
            }

            if (typeFilter !== "all") {
                aFilters.push(new Filter("file_type", FilterOperator.EQ, typeFilter));
            }

            var oCombinedFilter = new Filter({
                filters: aFilters,
                and: true
            });

            this.byId("documentGrid").getBinding("content").filter(aFilters.length > 0 ? oCombinedFilter : []);
            this.byId("documentList").getBinding("items").filter(aFilters.length > 0 ? oCombinedFilter : []);

            this.showMessageToast("Filters applied");
        },

        onViewModeChange: function (oEvent) {
            var sSelectedKey = oEvent.getParameter("item").getKey();
            this.getModel("app").setProperty("/viewMode", sSelectedKey);
        },

        onUploadPress: function () {
            var that = this;

            // Create file uploader dialog if not exists
            if (!this._uploadDialog) {
                this._uploadDialog = new sap.m.Dialog({
                    title: "Upload Document",
                    contentWidth: "500px",
                    content: [
                        new sap.m.VBox({
                            items: [
                                new sap.m.Label({ text: "Select file to upload" }),
                                new sap.ui.unified.FileUploader({
                                    id: "fileUploader",
                                    name: "file",
                                    uploadOnChange: false,
                                    multiple: false,
                                    fileType: ["pdf", "xlsx", "xls", "docx", "doc", "txt"],
                                    mimeType: ["application/pdf", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", 
                                              "application/vnd.ms-excel", "application/msword", 
                                              "application/vnd.openxmlformats-officedocument.wordprocessingml.document", "text/plain"],
                                    style: "Emphasized",
                                    buttonText: "Select File",
                                    width: "100%"
                                }),
                                new sap.m.Label({ text: "Storage Option", class: "sapUiSmallMarginTop" }),
                                new sap.m.Select({
                                    id: "storageTypeSelect",
                                    width: "100%",
                                    selectedKey: "create_embeddings",
                                    items: [
                                        new sap.ui.core.Item({ 
                                            key: "create_embeddings", 
                                            text: "Permanent Storage (with embeddings)" 
                                        }),
                                        new sap.ui.core.Item({ 
                                            key: "session_only", 
                                            text: "Session Only (no embeddings)" 
                                        })
                                    ]
                                })
                            ]
                        })
                    ],
                    beginButton: new sap.m.Button({
                        text: "Upload",
                        type: "Emphasized",
                        press: function () {
                            that._executeUpload();
                        }
                    }),
                    endButton: new sap.m.Button({
                        text: "Cancel",
                        press: function () {
                            that._uploadDialog.close();
                        }
                    })
                });
            }

            this._uploadDialog.open();
        },

        _executeUpload: function () {
            var oFileUploader = sap.ui.getCore().byId("fileUploader");
            var oFile = oFileUploader.oFileUpload.files[0];

            if (!oFile) {
                this.showErrorMessage("Please select a file first");
                return;
            }

            var storageType = sap.ui.getCore().byId("storageTypeSelect").getSelectedKey();
            var that = this;

            // Close upload dialog
            this._uploadDialog.close();

            // Create progress dialog
            this._createProgressDialog(oFile.name);

            // Prepare form data
            var formData = new FormData();
            formData.append("file", oFile);
            formData.append("storage_type", storageType);

            // Get or create session ID
            var oModel = this.getModel("app");
            var sSessionId = oModel.getProperty("/sessionId");
            if (!sSessionId) {
                sSessionId = this._generateUUID();
                oModel.setProperty("/sessionId", sSessionId);
            }
            formData.append("session_id", sSessionId);

            // Generate stream ID for progress tracking
            var streamId = "stream-" + Date.now() + "-" + Math.random().toString(36).substr(2, 9);
            formData.append("stream_id", streamId);

            // Connect to SSE stream first
            that._connectToProgressStream(streamId, oFile.name);

            // Upload file with progress tracking
            fetch("/api/upload", {
                method: "POST",
                body: formData,
                credentials: "include"
            })
            .catch(function (error) {
                console.error("Upload request error:", error);
                // Don't close dialog here - let SSE handle completion
            });
        },

        _createProgressDialog: function (filename) {
            var that = this;

            if (!this._progressDialog) {
                this._progressDialog = new sap.m.Dialog({
                    title: "Processing Document",
                    contentWidth: "600px",
                    content: [
                        new sap.m.VBox({
                            items: [
                                new sap.m.Text({
                                    id: "progressFilename",
                                    text: ""
                                }).addStyleClass("sapUiSmallMarginBottom"),
                                new sap.m.ProgressIndicator({
                                    id: "progressIndicator",
                                    percentValue: 0,
                                    displayValue: "Starting...",
                                    showValue: true,
                                    state: "None"
                                }).addStyleClass("sapUiMediumMarginBottom"),
                                new sap.m.VBox({
                                    id: "progressMessages",
                                    width: "100%"
                                }).addStyleClass("sapUiSmallMarginTop")
                            ]
                        })
                    ],
                    endButton: new sap.m.Button({
                        text: "Close",
                        enabled: false,
                        id: "progressCloseButton",
                        press: function () {
                            that._closeProgressDialog();
                        }
                    })
                });
            }

            // Reset and show dialog
            sap.ui.getCore().byId("progressFilename").setText("📄 " + filename);
            sap.ui.getCore().byId("progressIndicator").setPercentValue(0);
            sap.ui.getCore().byId("progressIndicator").setDisplayValue("Starting...");
            sap.ui.getCore().byId("progressIndicator").setState("None");
            sap.ui.getCore().byId("progressMessages").destroyItems();
            sap.ui.getCore().byId("progressCloseButton").setEnabled(false);

            this._progressDialog.open();
        },

        _connectToProgressStream: function (streamId, filename) {
            var that = this;
            var sseUrl = "/api/progress/" + streamId;

            // Create EventSource for SSE
            var eventSource = new EventSource(sseUrl);

            eventSource.onmessage = function (event) {
                try {
                    var data = JSON.parse(event.data);
                    that._handleProgressEvent(data);
                } catch (e) {
                    console.error("Error parsing SSE event:", e);
                }
            };

            eventSource.onerror = function (error) {
                console.error("SSE connection error:", error);
                eventSource.close();
                that._closeProgressDialog();
                that.showErrorMessage("Connection to progress stream lost");
            };

            // Store reference for cleanup
            this._currentEventSource = eventSource;
        },

        _handleProgressEvent: function (event) {
            var progressIndicator = sap.ui.getCore().byId("progressIndicator");
            var messagesBox = sap.ui.getCore().byId("progressMessages");

            // Handle different event types
            if (event.type === "stage_progress") {
                // Update progress bar
                progressIndicator.setPercentValue(event.progress || 0);
                progressIndicator.setDisplayValue(event.message || "Processing...");

                if (event.status === "complete") {
                    progressIndicator.setState("Success");
                } else if (event.status === "error" || event.status === "rejected") {
                    progressIndicator.setState("Error");
                } else {
                    progressIndicator.setState("Information");
                }
            } else if (event.type === "agent_message") {
                // Handle agent messages (including rejection messages)
                var messageText = event.message || "";
                var icon = "sap-icon://message-information";
                var iconColor = "#0854a0";

                // Check if this is a rejection message
                if (messageText.toLowerCase().includes("rejected")) {
                    icon = "sap-icon://warning";
                    iconColor = "#e9730c";
                    progressIndicator.setState("Warning");
                    progressIndicator.setDisplayValue("Document Rejected");
                }

                var agentMsg = new sap.m.VBox({
                    items: [
                        new sap.m.HBox({
                            alignItems: "Center",
                            items: [
                                new sap.ui.core.Icon({
                                    src: icon,
                                    size: "1rem",
                                    color: iconColor
                                }).addStyleClass("sapUiTinyMarginEnd"),
                                new sap.m.Text({
                                    text: messageText
                                })
                            ]
                        })
                    ]
                }).addStyleClass("sapUiTinyMarginBottom");

                messagesBox.addItem(agentMsg);

                // If rejected, enable close button immediately
                if (messageText.toLowerCase().includes("rejected")) {
                    sap.ui.getCore().byId("progressCloseButton").setEnabled(true);
                }
            } else if (event.type === "agent_activity") {
                // Add agent activity message
                var icon = this._getAgentIcon(event.status);
                var message = new sap.m.HBox({
                    alignItems: "Center",
                    items: [
                        new sap.ui.core.Icon({
                            src: icon,
                            size: "1rem"
                        }).addStyleClass("sapUiTinyMarginEnd"),
                        new sap.m.Text({
                            text: event.agent + ": " + event.message
                        })
                    ]
                }).addStyleClass("sapUiTinyMarginBottom");

                messagesBox.addItem(message);
            } else if (event.type === "a2a_communication") {
                // Add A2A communication message (highlight these)
                var commMessage = new sap.m.HBox({
                    alignItems: "Center",
                    items: [
                        new sap.ui.core.Icon({
                            src: "sap-icon://share",
                            size: "1rem",
                            color: "#0854a0"
                        }).addStyleClass("sapUiTinyMarginEnd"),
                        new sap.m.Text({
                            text: event.from_agent + " → " + event.to_agent + ": " + event.message
                        }).addStyleClass("sapUiSmallMarginEnd")
                    ]
                }).addStyleClass("sapUiTinyMarginBottom");

                messagesBox.addItem(commMessage);
            }

            // Auto-scroll to bottom
            setTimeout(function () {
                var oDialog = messagesBox.getParent().getParent();
                if (oDialog && oDialog.$()) {
                    var scrollDiv = oDialog.$().find(".sapMDialogScroll");
                    if (scrollDiv.length > 0) {
                        scrollDiv.scrollTop(scrollDiv[0].scrollHeight);
                    }
                }
            }, 100);

            // Check if processing is complete or rejected
            if (event.type === "stage_progress" && (event.status === "complete" || event.status === "rejected")) {
                // Enable close button
                sap.ui.getCore().byId("progressCloseButton").setEnabled(true);

                // Close EventSource
                if (this._currentEventSource) {
                    this._currentEventSource.close();
                    this._currentEventSource = null;
                }

                // Determine message based on status
                var completionMessage = event.status === "rejected" 
                    ? "⚠️ Document was rejected by Gatekeeper" 
                    : "✅ Document processing complete!";

                // Auto-close after 5 seconds (longer for rejection to read message)
                var autoCloseDelay = event.status === "rejected" ? 5000 : 3000;
                setTimeout(function () {
                    this._closeProgressDialog();
                    if (event.status === "rejected") {
                        this.showErrorMessage(completionMessage);
                    } else {
                        this.showMessageToast(completionMessage);
                    }
                    this.loadDocuments();
                }.bind(this), autoCloseDelay);
            }
        },

        _getAgentIcon: function (status) {
            switch (status) {
                case "started":
                    return "sap-icon://begin";
                case "progress":
                    return "sap-icon://process";
                case "complete":
                    return "sap-icon://accept";
                case "error":
                    return "sap-icon://error";
                default:
                    return "sap-icon://message-information";
            }
        },

        _closeProgressDialog: function () {
            if (this._progressDialog) {
                this._progressDialog.close();
            }

            // Close EventSource if still open
            if (this._currentEventSource) {
                this._currentEventSource.close();
                this._currentEventSource = null;
            }
        },

        onRefreshPress: function () {
            this.loadDocuments();
        },

        onChatAboutDocument: function (oEvent) {
            // Get document from event source
            var oSource = oEvent.getSource();
            var oBindingContext = oSource.getBindingContext("app");
            var oDocument = oBindingContext.getObject();
            var that = this;

            // Get or create session ID
            var oModel = this.getModel("app");
            var sSessionId = oModel.getProperty("/sessionId");
            if (!sSessionId) {
                sSessionId = this._generateUUID();
                oModel.setProperty("/sessionId", sSessionId);
            }

            // Show loading message
            this.setBusy(true);

            // Call backend to load document into session
            fetch("/api/load-document-to-session", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                credentials: "include",
                body: JSON.stringify({
                    doc_id: oDocument.id,
                    session_id: sSessionId
                })
            })
            .then(function (response) {
                if (!response.ok) {
                    throw new Error("Failed to load document to session");
                }
                return response.json();
            })
            .then(function (data) {
                that.setBusy(false);

                if (data.success) {
                    // Navigate to chat
                    that.getRouter().navTo("RouteChat");

                    // Add document to active context with storage type
                    var aActiveDocuments = oModel.getProperty("/activeDocuments") || [];

                    // Check if already in context
                    var bExists = aActiveDocuments.some(function (doc) {
                        return doc.id === oDocument.id;
                    });

                    if (!bExists) {
                        // Add storage_type to document
                        var oDocWithStorage = Object.assign({}, oDocument, {
                            storage_type: data.storage_type || "permanent"
                        });
                        aActiveDocuments.push(oDocWithStorage);
                        oModel.setProperty("/activeDocuments", aActiveDocuments);
                    }

                    // Add a success message to chat
                    setTimeout(function () {
                        var aMessages = oModel.getProperty("/messages");
                        aMessages.push({
                            type: "agent",
                            agentName: "System",
                            agentType: "system",
                            content: "<p>📄 <strong>" + oDocument.name + "</strong> has been loaded into your session.</p>" +
                                    "<p>You can now ask me questions about this document!</p>",
                            timestamp: new Date().toLocaleTimeString(),
                            status: "complete"
                        });
                        oModel.setProperty("/messages", aMessages);
                    }, 500);

                    that.showMessageToast("Document loaded successfully");
                } else {
                    that.showErrorMessage("Failed to load document: " + (data.error || "Unknown error"));
                }
            })
            .catch(function (error) {
                that.setBusy(false);
                that.showErrorMessage("Failed to load document to session: " + error.message);
            });
        },

        _generateUUID: function () {
            // Simple UUID generation
            return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
                var r = Math.random() * 16 | 0,
                    v = c === 'x' ? r : (r & 0x3 | 0x8);
                return v.toString(16);
            });
        },

        onViewDocument: function (oEvent) {
            var oSource = oEvent.getSource();
            var oBindingContext = oSource.getBindingContext("app");
            var oDocument = oBindingContext.getObject();
            var that = this;

            // Create viewer dialog if not exists
            if (!this._viewerDialog) {
                this._viewerDialog = new sap.m.Dialog({
                    title: "Document Viewer",
                    contentWidth: "90%",
                    contentHeight: "90%",
                    resizable: true,
                    draggable: true,
                    content: [
                        new sap.ui.core.HTML({
                            id: "documentViewerContent",
                            content: ""
                        })
                    ],
                    endButton: new sap.m.Button({
                        text: "Close",
                        press: function () {
                            that._viewerDialog.close();
                        }
                    }),
                    afterClose: function () {
                        // Clear content
                        sap.ui.getCore().byId("documentViewerContent").setContent("");
                    }
                });
            }

            // Set dialog title with filename
            this._viewerDialog.setTitle(oDocument.name);

            // Build view URL
            var sViewUrl = "/api/documents/" + oDocument.id + "/view";

            // Create content based on file type
            var sContent = "";
            var fileType = oDocument.file_type.toLowerCase();

            if (fileType === "pdf") {
                // PDF viewer
                sContent = '<iframe src="' + sViewUrl + '" style="width:100%; height:100%; border:none;"></iframe>';
            } else if (["png", "jpg", "jpeg", "gif"].indexOf(fileType) !== -1) {
                // Image viewer
                sContent = '<div style="text-align:center; padding:20px;"><img src="' + sViewUrl + '" style="max-width:100%; max-height:100%;"/></div>';
            } else if (["docx", "xlsx", "pptx"].indexOf(fileType) !== -1) {
                // Office documents - show message with download option
                sContent = '<div style="padding:40px; text-align:center;">' +
                    '<div style="font-size:48px; margin-bottom:20px;">📄</div>' +
                    '<h2>' + oDocument.name + '</h2>' +
                    '<p>This file type cannot be previewed inline.</p>' +
                    '<p>Please download the file to view it.</p>' +
                    '<button onclick="window.open(\'/api/documents/' + oDocument.id + '/download\', \'_blank\')" ' +
                    'style="margin-top:20px; padding:10px 20px; font-size:14px; cursor:pointer; ' +
                    'background-color:#0854a0; color:white; border:none; border-radius:4px;">' +
                    'Download File</button>' +
                    '</div>';
            } else {
                // Unknown type
                sContent = '<div style="padding:40px; text-align:center;">' +
                    '<p>Unable to preview this file type.</p>' +
                    '<button onclick="window.open(\'/api/documents/' + oDocument.id + '/download\', \'_blank\')" ' +
                    'style="margin-top:20px; padding:10px 20px; font-size:14px; cursor:pointer; ' +
                    'background-color:#0854a0; color:white; border:none; border-radius:4px;">' +
                    'Download File</button>' +
                    '</div>';
            }

            // Set content and open dialog
            sap.ui.getCore().byId("documentViewerContent").setContent(sContent);
            this._viewerDialog.open();
        },

        onDownloadDocument: function (oEvent) {
            var oSource = oEvent.getSource();
            var oBindingContext = oSource.getBindingContext("app");
            var oDocument = oBindingContext.getObject();

            // Trigger download
            var sDownloadUrl = "/api/documents/" + oDocument.id + "/download";
            var link = document.createElement("a");
            link.href = sDownloadUrl;
            link.download = oDocument.name;
            document.body.appendChild(link);
            link.click();
            document.body.removeChild(link);

            this.showMessageToast("Downloading " + oDocument.name);
        },

        onDocumentPress: function (oEvent) {
            var oSource = oEvent.getSource();
            var sDocumentId = oSource.data("documentId");
            this.showMessageToast("Opening document: " + sDocumentId);
            // Navigate to document detail view (to be implemented)
        }
    });
});
