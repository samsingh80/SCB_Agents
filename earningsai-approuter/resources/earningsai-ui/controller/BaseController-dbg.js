sap.ui.define([
    "sap/ui/core/mvc/Controller",
    "sap/ui/core/routing/History",
    "sap/m/MessageBox",
    "sap/m/MessageToast"
], function (Controller, History, MessageBox, MessageToast) {
    "use strict";

    return Controller.extend("com.earningsai.controller.BaseController", {
        /**
         * Convenience method for accessing the router in every controller of the application.
         * @public
         * @returns {sap.ui.core.routing.Router} the router for this component
         */
        getRouter: function () {
            return this.getOwnerComponent().getRouter();
        },

        /**
         * Convenience method for getting the view model by name in every controller of the application.
         * @public
         * @param {string} sName the model name
         * @returns {sap.ui.model.Model} the model instance
         */
        getModel: function (sName) {
            return this.getView().getModel(sName);
        },

        /**
         * Convenience method for setting the view model in every controller of the application.
         * @public
         * @param {sap.ui.model.Model} oModel the model instance
         * @param {string} sName the model name
         * @returns {sap.ui.core.mvc.View} the view instance
         */
        setModel: function (oModel, sName) {
            return this.getView().setModel(oModel, sName);
        },

        /**
         * Convenience method for getting the resource bundle.
         * @public
         * @returns {sap.ui.model.resource.ResourceModel} the resourceModel of the component
         */
        getResourceBundle: function () {
            return this.getOwnerComponent().getModel("i18n").getResourceBundle();
        },

        /**
         * Event handler for navigating back.
         * @public
         */
        onNavBack: function () {
            var sPreviousHash = History.getInstance().getPreviousHash();

            if (sPreviousHash !== undefined) {
                window.history.go(-1);
            } else {
                this.getRouter().navTo("RouteHome", {}, true);
            }
        },

        /**
         * Show a message toast
         * @public
         * @param {string} sMessage the message to show
         */
        showMessageToast: function (sMessage) {
            MessageToast.show(sMessage, {
                duration: 3000,
                width: "15em"
            });
        },

        /**
         * Show an error message box
         * @public
         * @param {string} sMessage the error message
         */
        showErrorMessage: function (sMessage) {
            MessageBox.error(sMessage);
        },

        /**
         * Show a success message box
         * @public
         * @param {string} sMessage the success message
         */
        showSuccessMessage: function (sMessage) {
            MessageBox.success(sMessage);
        },

        /**
         * Show a confirmation dialog
         * @public
         * @param {string} sMessage the confirmation message
         * @param {function} fnOnConfirm callback when user confirms
         */
        showConfirmDialog: function (sMessage, fnOnConfirm) {
            MessageBox.confirm(sMessage, {
                onClose: function (oAction) {
                    if (oAction === MessageBox.Action.OK && fnOnConfirm) {
                        fnOnConfirm();
                    }
                }
            });
        },

        /**
         * Set busy indicator for the view
         * @public
         * @param {boolean} bBusy busy state
         */
        setBusy: function (bBusy) {
            this.getView().setBusy(bBusy);
        }
    });
});
