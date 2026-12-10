// CI/CD pipeline for the Student Notes app (Flask + PostgreSQL) - FA23-BSE-065
pipeline {
    agent any

    triggers {
        githubPush()            // started by the GitHub webhook on every push
    }

    options {
        timestamps()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    environment {
        APP_IMAGE   = "notes-app:${BUILD_NUMBER}"
        TEST_IMAGE  = "notes-selenium:${BUILD_NUMBER}"
        NETWORK     = 'notes-net'
        DB_NAME     = 'notesdb'
        DB_USER     = 'notes'
        DB_PASSWORD = 'notes'
        APP_PORT    = '5000'
    }

    stages {
        stage('Stage 1: Code Linting') {
            steps {
                checkout scm                         // fetch the code from GitHub
                sh 'rm -rf reports && mkdir -p reports'
                script {
                    docker.image('python:3.12-slim').inside('-e HOME=/tmp') {
                        sh '''
                            pip install --user --quiet flake8
                            python -m flake8 --version
                            python -m flake8 --exit-zero --tee --output-file reports/flake8.txt app.py wsgi.py selenium-tests/
                        '''
                    }
                }
                // publish the lint results (Warnings Next Generation plugin)
                recordIssues(tools: [flake8(pattern: 'reports/flake8.txt')])
                archiveArtifacts artifacts: 'reports/flake8.txt', allowEmptyArchive: true
                // stop the pipeline when flake8 found any problem
                sh '''
                    if [ -s reports/flake8.txt ]; then
                        echo "Linting FAILED: $(wc -l < reports/flake8.txt) issue(s) found"; exit 1
                    fi
                    echo "Linting PASSED: no issues found"
                '''
            }
        }

        stage('Stage 2: Code Build') {
            steps {
                script {
                    docker.image('python:3.12-slim').inside('-e HOME=/tmp') {
                        sh '''
                            python -m venv venv
                            . venv/bin/activate
                            pip install --quiet -r requirements.txt
                            pip list | grep -Ei "flask|psycopg2|gunicorn"
                            python -m compileall -q app.py wsgi.py
                            python -c "import app; print('Build OK - routes:', sorted(r.rule for r in app.app.url_map.iter_rules()))"
                        '''
                    }
                }
            }
        }

        stage('Stage 3: Containerized Deployment') {
            steps {
                script {
                    docker.build(env.APP_IMAGE, '.')   // Docker Pipeline plugin
                }
                sh '''
                    docker network inspect $NETWORK >/dev/null 2>&1 || docker network create $NETWORK

                    # database server in its own container (data kept in the notes-data volume)
                    if [ -z "$(docker ps -q -f name=^notes-db$)" ]; then
                        docker rm -f notes-db 2>/dev/null || true
                        docker run -d --name notes-db --network $NETWORK \
                            -e POSTGRES_DB=$DB_NAME -e POSTGRES_USER=$DB_USER -e POSTGRES_PASSWORD=$DB_PASSWORD \
                            -v notes-data:/var/lib/postgresql/data postgres:16-alpine
                    fi

                    # web application in a separate container, published on port 5000
                    docker rm -f notes-app 2>/dev/null || true
                    docker run -d --name notes-app --network $NETWORK -p $APP_PORT:5000 \
                        -e DB_HOST=notes-db -e DB_NAME=$DB_NAME -e DB_USER=$DB_USER -e DB_PASSWORD=$DB_PASSWORD \
                        $APP_IMAGE

                    # verify the app answers on its port and can talk to the database
                    for i in $(seq 1 30); do
                        if curl -sf http://localhost:$APP_PORT/health; then echo; break; fi
                        sleep 2
                    done
                    curl -sf http://localhost:$APP_PORT/health | grep '"database":"connected"'
                    curl -s -o /dev/null -w "Home page HTTP status: %{http_code}\\n" http://localhost:$APP_PORT/
                    docker ps --filter name=notes- --format "table {{.Names}}\\t{{.Image}}\\t{{.Status}}\\t{{.Ports}}"
                '''
            }
        }

        stage('Stage 4: Containerized Selenium Testing') {
            steps {
                script {
                    docker.build(env.TEST_IMAGE, 'selenium-tests')
                }
                sh '''
                    docker run --rm --network $NETWORK \
                        -u $(id -u):$(id -g) -e HOME=/tmp \
                        -e BASE_URL=http://notes-app:5000 \
                        -v "$WORKSPACE/reports:/tests/reports" \
                        $TEST_IMAGE
                '''
            }
            post {
                always {
                    junit allowEmptyResults: true, testResults: 'reports/report.xml'
                    archiveArtifacts artifacts: 'reports/report.xml', allowEmptyArchive: true
                }
            }
        }
    }

    // Stage 5: email notification for every result (success and failure)
    post {
        always {
            script {
                // report.xml exists only if Stage 4 ran; otherwise send the lint report
                def hasReport = fileExists('reports/report.xml')
                def note = hasReport ?
                    'The Selenium test report (report.xml, JUnit XML format) is attached.' :
                    'The pipeline stopped before Stage 4, so the Selenium tests did not run ' +
                    'and no report.xml was produced. The flake8 lint report is attached instead.'
                emailext(
                    to: '$DEFAULT_RECIPIENTS',
                    subject: "Jenkins Build #${BUILD_NUMBER} - ${currentBuild.currentResult}: ${JOB_NAME}",
                    body: """Jenkins CI/CD pipeline finished.

Job: ${JOB_NAME}
Build number: ${BUILD_NUMBER}
Status: ${currentBuild.currentResult}
Build URL: ${BUILD_URL}
Test results: ${BUILD_URL}testReport/

${note}
""",
                    attachmentsPattern: hasReport ? 'reports/report.xml' : 'reports/flake8.txt'
                )
            }
        }
    }
}
