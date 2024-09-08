import time
import oracledb
import os
# import logging
#
# logger = logging.getLogger('app')

ORA_USER = os.getenv('ORA_USER', "system")
ORA_PW = os.getenv('ORA_PW', "not-configured")
ORA_CONN = os.getenv('ORA_CONN', "not-configured")

def get_connection():
    connection = oracledb.connect(
        user=ORA_USER,
        password=ORA_PW,
        dsn=ORA_CONN)
    print("Successfully connected to Oracle Database")
    return connection


def test_todo_table(connection):
    # Create a table

    cursor = connection.cursor()
    cursor.execute("""
        begin
            execute immediate 'drop table todoitem';
            exception when others then if sqlcode <> -942 then raise; end if;
        end;""")

    cursor.execute("""
        create table todoitem (
            id number generated always as identity,
            description varchar2(4000),
            creation_ts timestamp with time zone default current_timestamp,
            done number(1,0),
            primary key (id))""")

    # Insert some data

    rows = [ ("Task 1", 0 ),
             ("Task 2", 0 ),
             ("Task 3", 1 ),
             ("Task 4", 0 ),
             ("Task 5", 1 ) ]

    cursor.executemany("insert into todoitem (description, done) values(:1, :2)", rows)
    print(cursor.rowcount, "Rows Inserted")

    connection.commit()

    # Now query the rows back
    for row in cursor.execute('select description, done from todoitem'):
        if row[1]:
            print(row[0], "is done")
        else:
            print(row[0], "is NOT done")


if __name__ == '__main__':

    print(f'environment: ORA_USER {ORA_USER}')
    print(f'environment: ORA_PW {ORA_PW}')
    print(f'environment: ORA_CONN {ORA_CONN}')

    conn = get_connection()
    test_todo_table(conn)
    # print('sleeping ...')
    # time.sleep(30)

