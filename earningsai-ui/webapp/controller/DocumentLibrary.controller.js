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
            this.showMessageToast("Upload functionality will be available in Phase 4");
            // Navigate to chat for now
            this.getRouter().navTo("RouteChat");
        },

        onRefreshPress: function () {
            this.loadDocuments();
        },

        onChatAboutDocument: function (oEvent) {
            // Get document from event source
            var oSource = oEvent.getSource();
            var oBindingContext = oSource.getBindingContext("app");
            var oDocument = oBindingContext.getObject();

            // Navigate to chat
            this.getRouter().navTo("RouteChat");

            // Add document to active context
            var oModel = this.getModel("app");
            var aActiveDocuments = oModel.getProperty("/activeDocuments") || [];

            // Check if already in context
            var bExists = aActiveDocuments.some(function (doc) {
                return doc.id === oDocument.id;
            });

            if (!bExists) {
                aActiveDocuments.push(oDocument);
                oModel.setProperty("/activeDocuments", aActiveDocuments);
            }

            // Add a message to chat
            setTimeout(function () {
                var aMessages = oModel.getProperty("/messages");
                aMessages.push({
                    type: "agent",
                    agentName: "System",
                    agentType: "system",
                    content: "<p>📄 <strong>" + oDocument.name + "</strong> has been added to the conversation context.</p>" +
                            "<p>You can now ask me questions about this document!</p>",
                    timestamp: new Date().toLocaleTimeString(),
                    status: "complete"
                });
                oModel.setProperty("/messages", aMessages);
            }, 500);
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
