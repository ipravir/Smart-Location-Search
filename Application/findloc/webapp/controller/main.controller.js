sap.ui.define([
    "sap/ui/core/mvc/Controller",
    "sap/ui/model/json/JSONModel",
    "findloc/findloc/controller/LocationService",
    "sap/m/MessageToast",
    "sap/ui/core/Fragment",
    "sap/ui/model/Filter",
    "sap/ui/model/FilterOperator",
    "sap/ui/core/BusyIndicator",
    "sap/ui/core/HTML",
], (Controller, JSONModel, LocationService, MessageToast, Fragment, Filter, FilterOperator, BusyIndicator, HTML) => {
    "use strict";

    return Controller.extend("findloc.findloc.controller.main", {
        onInit() {
            this._sModelName = "qwen3:1.7b";
            this._oLocationService = new LocationService();

            const oViewModel = new JSONModel({
                searchEngine: "OS",
                searchQuery: "",
                busy: false,
                spots: []
            });
            this.getView().setModel(oViewModel, "viewModel");
            oViewModel.setProperty("/searchQuery", "Route me to...")

            const oSelectedSpotModel = new JSONModel({});
            this.getView().setModel(oSelectedSpotModel, "selectedSpot");

            // Store Google Map instance & markers reference
            this._oGoogleMap = null;
            this._aGoogleMarkers = [];
        },

        onSearchLocation: async function () {

            const oViewModel = this.getView().getModel("viewModel");
            const sEngine = oViewModel.getProperty("/searchEngine");
            const sQuery = oViewModel.getProperty("/searchQuery");

            if (typeof sQuery !== "string" || sQuery.trim().length === 0) {
                this.showError(this.getResourceBundle().getText("validationEmptyQuery"));
                return;
            }
            BusyIndicator.show(0);
            oViewModel.setProperty("/busy", true);
            oViewModel.setProperty("/spots", []);

            try {
                const aLocations = await this._oLocationService.fetchLocation(sEngine, sQuery, this._sModelName);

                // Format points for GeoMap Spots (Required string layout: "Longitude;Latitude;0")
                const aSpots = aLocations.map(function (oLoc, iIndex) {
                    return {
                        key: oLoc.key,
                        pos: `${oLoc.longitude};${oLoc.latitude};0`,
                        tooltip: oLoc.label,
                        type: "Success" // Red map pin marker
                    };
                });
                oViewModel.setProperty("/spots", aSpots);

                BusyIndicator.hide();
                MessageToast.show(this.getResourceBundle().getText("locationFound"));
                oViewModel.setProperty("/busy", true);
            } catch (oError) {
                BusyIndicator.hide();
                MessageToast.show(aLocations.inforamtion);
                oViewModel.setProperty("/busy", true);
            } finally {
                BusyIndicator.hide();
                oViewModel.setProperty("/busy", true);
            }
        },

        onSpotClick: async function (oEvent) {
            const oSpotInstance = oEvent.getParameter("instance");
            const oBindingContext = oSpotInstance.getBindingContext("viewModel");
            if (!oBindingContext) {
                return;
            }
            const oSpotData = oBindingContext.getObject();

            // Extract coordinates from "Longitude;Latitude;0" string
            const aPos = (oSpotData.key || "").split("_");
            const sISO2C = aPos[0] || "N/A";
            const sLOCID = aPos[1] || "N/A";

            // Update Selected Spot Model for the Card
            const oLocationDetail = await this._fetchLocationSetDetail(sISO2C, sLOCID);

            // Build Google Maps query URL from spot coordinates or capital name
            const sLat = oLocationDetail.Lattd;
            const sLng = oLocationDetail.Lngtd;

            // Target radius in meters
            const iMetersRadius = 500;
            const iZoomLevel = this._convertMetersToZoom(iMetersRadius); // Returns 15

            let sGoogleMapsUrl = "";
            sGoogleMapsUrl = `https://www.google.com/maps?q=${encodeURIComponent(sLat)},${encodeURIComponent(sLng)}&z=${iZoomLevel}`;
            
            // 2. Populate selectedSpot JSON Model for card fragment
            const oSelectedSpotModel = this.getView().getModel("selectedSpot");
            oSelectedSpotModel.setData({
                iso2Code: oLocationDetail.Iso2c || "N/A",
                iso3Code: oLocationDetail.Iso3c || "N/A",
                phoneCode: oLocationDetail.Phncd || "N/A",
                contentName: oLocationDetail.Cntnm || "N/A",
                locationName: oLocationDetail.Locnm || "N/A",
                countryCapital: oLocationDetail.Cpitl || "N/A",
                areaSqKm: oLocationDetail.Arask || "N/A",
                currency: oLocationDetail.Curnm || "N/A",
                alternateName: oLocationDetail.Altnm || "N/A",
                // Pass base64 image payload to card avatar/image control
                countryFlag: oLocationDetail.Cnflg || oLocationDetail.Flag || "",
                googleMapsUrl: sGoogleMapsUrl,
                countryName: oLocationDetail.Dscrp,
            });


            await this._openLocationCardDialog();
        },

        _openLocationCardDialog: async function () {
            if (!this._pLocationDialog) {
                this._pLocationDialog = Fragment.load({
                    id: this.getView().getId(),
                    name: "findloc.findloc.view.LocationCard",
                    controller: this
                }).then(function (oDialog) {
                    this.getView().addDependent(oDialog);
                    return oDialog;
                }.bind(this));
            }

            const oDialog = await this._pLocationDialog;
            oDialog.open();
        },

        /**
         * Event Handler: Close the Card Fragment Dialog
         */
        onCloseLocationDialog: async function () {
            const oDialog = await this._pLocationDialog;
            if (oDialog) {
                oDialog.close();
            }
        },

        _convertMetersToZoom: function (iMeters) {
            if (iMeters <= 100) return 18;  // ~100m (Building view)
            if (iMeters <= 250) return 16;  // ~250m (Street view)
            if (iMeters <= 500) return 15;  // ~500m (Neighborhood view)
            if (iMeters <= 1000) return 14; // ~1km (District view)
            if (iMeters <= 5000) return 12; // ~5km (City view)
            return 10;                     // >5km (Region view)
        },

        _fetchLocationSetDetail: function (sIso2c, sLocid) {
            const oODataModel = this.getView().getModel();

            // Construct Filter array for Iso2c and Locid
            const aFilters = [
                new Filter("Iso2c", FilterOperator.EQ, sIso2c),
                new Filter("Locid", FilterOperator.EQ, parseInt(sLocid))
            ];

            return new Promise(function (resolve, reject) {
                oODataModel.read("/locationSet", {
                    filters: aFilters,
                    success: function (oData) {
                        // Validate array response
                        if (oData && Array.isArray(oData.results) && oData.results.length > 0) {
                            resolve(oData.results[0]);
                        } else {
                            reject(new Error("No matching location details found for given parameters."));
                        }
                    },
                    error: function (oError) {
                        let sMsg = "Error fetching location details from locationSet.";
                        try {
                            const oParsedError = JSON.parse(oError.responseText);
                            sMsg = oParsedError.error.message.value;
                        } catch (e) {
                            // Fallback default message
                        }
                        reject(new Error(sMsg));
                    }
                });
            });
        },

        showError: function (sMessage) {
            MessageBox.error(sMessage);
        },

        onOpenGoogleMaps: function () {
            const oSelectedSpotModel = this.getView().getModel("selectedSpot");
            const sUrl = oSelectedSpotModel ? oSelectedSpotModel.getProperty("/googleMapsUrl") : "";

            if (!sUrl) {
                MessageToast.show("No valid Google Maps URL available for this location.");
                return;
            }

            // Open link in a new tab
            const oNewTab = window.open(sUrl, "_blank", "noopener,noreferrer");

            if (oNewTab) {
                oNewTab.focus();
            } else {
                MessageToast.show("Pop-up blocked. Please enable pop-ups for this site.");
            }
        }

    });
});