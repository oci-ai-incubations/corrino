

#export ORA_PASS=$(kubectl get secret/freedb-admin-secret -n oracle23ai -o jsonpath='{.data.oracle_pwd}' | base64 -d)
#export ORACLE_SID=$(kubectl get singleinstancedatabase -n oracle23ai -o 'jsonpath={.items[0].metadata.name}')
#export ORA_POD=$(kubectl get pods -n oracle23ai -o jsonpath='{.items[0].metadata.name}')
#export ORA_CONN=$(kubectl get singleinstancedatabase ${ORACLE_SID} -n oracle23ai -o "jsonpath={.status.connectString}")
#kubectl exec -it pods/${ORA_POD} -n oracle23ai -- sqlplus sys/${ORA_PASS}@${ORACLE_SID} as sysdba

export ORA_PASS="FrodoBagginzzOK2##"
export ORACLE_SID="FREE"
export ORA_POD="db23ai-2-awuqh"
export ORA_CONN="db23ai-2:1521/FREE"

kubectl exec -it pods/${ORA_POD} -- sqlplus sys/${ORA_PASS}@${ORACLE_SID} as sysdba

create user c##vector identified by GANDALFwasHERE##;
grant create session, db_developer_role, unlimited tablespace to c##vector container=ALL;


# mod the recipe pod to use this user

        env:
        - name: username
          value: c##vector
        - name: password
          value: GANDALFwasHERE##
        - name: db_connection
          value: db23ai-2:1521/FREE
        - name: config_dir
          value: /data/docs
        - name: pdf_dir
          value: /data/docs/
        - name: model_path
          value: /data/model

$ DO NOT USE $$ in passwords!
