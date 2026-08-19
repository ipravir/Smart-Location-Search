CLASS zcl_zgeo_dpc_ext DEFINITION
  PUBLIC
  INHERITING FROM zcl_zgeo_dpc
  CREATE PUBLIC.

  PUBLIC SECTION.
    METHODS /iwbep/if_mgw_appl_srv_runtime~create_deep_entity REDEFINITION.

  PROTECTED SECTION.
    METHODS locationset_get_entity    REDEFINITION.
    METHODS locationset_get_entityset REDEFINITION.
    METHODS regionset_get_entityset   REDEFINITION.

  PRIVATE SECTION.
ENDCLASS.


CLASS zcl_zgeo_dpc_ext IMPLEMENTATION.
* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Public Method ZCL_ZGEO_DPC_EXT->/IWBEP/IF_MGW_APPL_SRV_RUNTIME~CREATE_DEEP_ENTITY
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_ENTITY_NAME                 TYPE        STRING(optional)
* | [--->] IV_ENTITY_SET_NAME             TYPE        STRING(optional)
* | [--->] IV_SOURCE_NAME                 TYPE        STRING(optional)
* | [--->] IO_DATA_PROVIDER               TYPE REF TO /IWBEP/IF_MGW_ENTRY_PROVIDER
* | [--->] IT_KEY_TAB                     TYPE        /IWBEP/T_MGW_NAME_VALUE_PAIR(optional)
* | [--->] IT_NAVIGATION_PATH             TYPE        /IWBEP/T_MGW_NAVIGATION_PATH(optional)
* | [--->] IO_EXPAND                      TYPE REF TO /IWBEP/IF_MGW_ODATA_EXPAND
* | [--->] IO_TECH_REQUEST_CONTEXT        TYPE REF TO /IWBEP/IF_MGW_REQ_ENTITY_C(optional)
* | [<---] ER_DEEP_ENTITY                 TYPE REF TO DATA
* | [!CX!] /IWBEP/CX_MGW_BUSI_EXCEPTION
* | [!CX!] /IWBEP/CX_MGW_TECH_EXCEPTION
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD /iwbep/if_mgw_appl_srv_runtime~create_deep_entity.
    DATA(lo_geo) = NEW zcl_geo_core( ).

    CASE iv_entity_set_name.
      WHEN 'countrySet'.
        DATA(ls_data) = lo_geo->insert_country( io_data_provider ).
    ENDCASE.
    IF ls_data-iso2c IS INITIAL.
      RAISE EXCEPTION NEW /iwbep/cx_mgw_busi_exception( textid  = /iwbep/cx_mgw_busi_exception=>business_error
                                                        message = 'Country ISO Alpha-2 code (Iso2c) is required.' ).
    ENDIF.
    copy_data_to_ref( EXPORTING is_data = ls_data
                      CHANGING  cr_data = er_deep_entity ).
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Protected Method ZCL_ZGEO_DPC_EXT->LOCATIONSET_GET_ENTITY
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_ENTITY_NAME                 TYPE        STRING
* | [--->] IV_ENTITY_SET_NAME             TYPE        STRING
* | [--->] IV_SOURCE_NAME                 TYPE        STRING
* | [--->] IT_KEY_TAB                     TYPE        /IWBEP/T_MGW_NAME_VALUE_PAIR
* | [--->] IO_REQUEST_OBJECT              TYPE REF TO /IWBEP/IF_MGW_REQ_ENTITY(optional)
* | [--->] IO_TECH_REQUEST_CONTEXT        TYPE REF TO /IWBEP/IF_MGW_REQ_ENTITY(optional)
* | [--->] IT_NAVIGATION_PATH             TYPE        /IWBEP/T_MGW_NAVIGATION_PATH
* | [<---] ER_ENTITY                      TYPE        ZCL_ZGEO_MPC=>TS_LOCATION
* | [<---] ES_RESPONSE_CONTEXT            TYPE        /IWBEP/IF_MGW_APPL_SRV_RUNTIME=>TY_S_MGW_RESPONSE_ENTITY_CNTXT
* | [!CX!] /IWBEP/CX_MGW_BUSI_EXCEPTION
* | [!CX!] /IWBEP/CX_MGW_TECH_EXCEPTION
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD locationset_get_entity.
    DATA(lv_locnm) = VALUE zgeo_locnm( it_key_tab[ name = 'Locnm' ]-value OPTIONAL ).
    IF lv_locnm IS INITIAL.
      RAISE EXCEPTION NEW /iwbep/cx_mgw_busi_exception( textid  = /iwbep/cx_mgw_busi_exception=>business_error
                                                        message = 'Key parameter is required.' ).
    ENDIF.
    DATA(lo_core) = NEW zcl_geo_core( ).
    er_entity = lo_core->get_location_details( lv_locnm ).
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Protected Method ZCL_ZGEO_DPC_EXT->LOCATIONSET_GET_ENTITYSET
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_ENTITY_NAME                 TYPE        STRING
* | [--->] IV_ENTITY_SET_NAME             TYPE        STRING
* | [--->] IV_SOURCE_NAME                 TYPE        STRING
* | [--->] IT_FILTER_SELECT_OPTIONS       TYPE        /IWBEP/T_MGW_SELECT_OPTION
* | [--->] IS_PAGING                      TYPE        /IWBEP/S_MGW_PAGING
* | [--->] IT_KEY_TAB                     TYPE        /IWBEP/T_MGW_NAME_VALUE_PAIR
* | [--->] IT_NAVIGATION_PATH             TYPE        /IWBEP/T_MGW_NAVIGATION_PATH
* | [--->] IT_ORDER                       TYPE        /IWBEP/T_MGW_SORTING_ORDER
* | [--->] IV_FILTER_STRING               TYPE        STRING
* | [--->] IV_SEARCH_STRING               TYPE        STRING
* | [--->] IO_TECH_REQUEST_CONTEXT        TYPE REF TO /IWBEP/IF_MGW_REQ_ENTITYSET(optional)
* | [<---] ET_ENTITYSET                   TYPE        ZCL_ZGEO_MPC=>TT_LOCATION
* | [<---] ES_RESPONSE_CONTEXT            TYPE        /IWBEP/IF_MGW_APPL_SRV_RUNTIME=>TY_S_MGW_RESPONSE_CONTEXT
* | [!CX!] /IWBEP/CX_MGW_BUSI_EXCEPTION
* | [!CX!] /IWBEP/CX_MGW_TECH_EXCEPTION
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD locationset_get_entityset.
    DATA lt_select_option TYPE /iwbep/t_mgw_select_option.

    TRY.
        " 1. Read filter select options via io_tech_request_context
        IF io_tech_request_context IS BOUND.
          lt_select_option = io_tech_request_context->get_filter( )->get_filter_select_options( ).
          DATA(lo_core) = NEW zcl_geo_core( ).
          IF lt_select_option IS NOT INITIAL.
            IF lines( lt_select_option ) = 2.
              DATA(ls_iso2c) = VALUE #(  lt_select_option[ property = 'ISO2C' ] OPTIONAL ).
              IF ls_iso2c IS NOT INITIAL.
                DATA(lv_iso2c) = VALUE zgeo_iso2c( ls_iso2c-select_options[ 1 ]-low OPTIONAL ).
              ENDIF.
              DATA(ls_locid) = VALUE #(  lt_select_option[ property = 'LOCID' ] OPTIONAL ).
              IF ls_locid IS NOT INITIAL.
                DATA(lv_locid) = VALUE zgeo_locid( ls_locid-select_options[ 1 ]-low OPTIONAL ).
              ENDIF.
              IF lv_iso2c IS INITIAL OR lv_locid IS INITIAL.
                RAISE EXCEPTION NEW /iwbep/cx_mgw_busi_exception( textid  = /iwbep/cx_mgw_busi_exception=>business_error
                                                                  message = 'filter parameters missing.' ).
              ELSE.
                APPEND lo_core->get_locations_details( iv_iso2c = lv_iso2c
                                                       iv_locid = lv_locid ) TO et_entityset.
                RETURN.
              ENDIF.
            ENDIF.
            DATA(ls_locnm) = VALUE #(  lt_select_option[ property = 'LOCNM' ] OPTIONAL ).
            DATA(lv_locnm) = VALUE zgeo_locnm( ls_locnm-select_options[ 1 ]-low OPTIONAL ).
            IF lv_locnm IS INITIAL.
              RAISE EXCEPTION NEW /iwbep/cx_mgw_busi_exception( textid  = /iwbep/cx_mgw_busi_exception=>business_error
                                                                message = 'Location Name is require.' ).
            ELSE.
              APPEND lo_core->get_location_details( lv_locnm ) TO et_entityset.
            ENDIF.
          ELSE.
            et_entityset = lo_core->get_all_country( ).
          ENDIF.
        ENDIF.
      CATCH cx_root INTO DATA(lx_root). " TODO: variable is assigned but never used (ABAP cleaner)
        RAISE EXCEPTION NEW /iwbep/cx_mgw_busi_exception( textid  = /iwbep/cx_mgw_busi_exception=>business_error
                                                          message = 'Location Name is require.' ).
    ENDTRY.
  ENDMETHOD.

* <SIGNATURE>---------------------------------------------------------------------------------------+
* | Instance Protected Method ZCL_ZGEO_DPC_EXT->REGIONSET_GET_ENTITYSET
* +-------------------------------------------------------------------------------------------------+
* | [--->] IV_ENTITY_NAME                 TYPE        STRING
* | [--->] IV_ENTITY_SET_NAME             TYPE        STRING
* | [--->] IV_SOURCE_NAME                 TYPE        STRING
* | [--->] IT_FILTER_SELECT_OPTIONS       TYPE        /IWBEP/T_MGW_SELECT_OPTION
* | [--->] IS_PAGING                      TYPE        /IWBEP/S_MGW_PAGING
* | [--->] IT_KEY_TAB                     TYPE        /IWBEP/T_MGW_NAME_VALUE_PAIR
* | [--->] IT_NAVIGATION_PATH             TYPE        /IWBEP/T_MGW_NAVIGATION_PATH
* | [--->] IT_ORDER                       TYPE        /IWBEP/T_MGW_SORTING_ORDER
* | [--->] IV_FILTER_STRING               TYPE        STRING
* | [--->] IV_SEARCH_STRING               TYPE        STRING
* | [--->] IO_TECH_REQUEST_CONTEXT        TYPE REF TO /IWBEP/IF_MGW_REQ_ENTITYSET(optional)
* | [<---] ET_ENTITYSET                   TYPE        ZCL_ZGEO_MPC=>TT_REGION
* | [<---] ES_RESPONSE_CONTEXT            TYPE        /IWBEP/IF_MGW_APPL_SRV_RUNTIME=>TY_S_MGW_RESPONSE_CONTEXT
* | [!CX!] /IWBEP/CX_MGW_BUSI_EXCEPTION
* | [!CX!] /IWBEP/CX_MGW_TECH_EXCEPTION
* +--------------------------------------------------------------------------------------</SIGNATURE>
  METHOD regionset_get_entityset.
    DATA(lt_select_option) = io_tech_request_context->get_filter( )->get_filter_select_options( ).
    IF lt_select_option IS NOT INITIAL.
      DATA(ls_iso2c) = VALUE #(  lt_select_option[ property = 'ISO2C' ] OPTIONAL ).
      IF ls_iso2c IS NOT INITIAL.
        DATA(lv_iso2c) = VALUE zgeo_iso2c( ls_iso2c-select_options[ 1 ]-low OPTIONAL ).
        IF lv_iso2c IS NOT INITIAL.
          DATA(lo_core) = NEW zcl_geo_core( ).
          et_entityset = lo_core->get_region_details_all( lv_iso2c ).
        ENDIF.
      ENDIF.
    ENDIF.
  ENDMETHOD.
ENDCLASS.
