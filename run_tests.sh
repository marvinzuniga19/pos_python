#!/bin/bash

# Script para ejecutar el test suite del Sistema POS
# Proporciona reportes detallados de cobertura y calidad

echo "🧪 Ejecutando Test Suite - Sistema POS v2.1"
echo "============================================="

# Verificar si estamos en el virtual environment
if [[ "$VIRTUAL_ENV" == "" ]]; then
    echo "⚠️  No se detectó virtual environment activado"
    echo "💡 Ejecuta: source venv/bin/activate"
    echo ""
fi

# Verificar dependencias de testing
echo "📦 Verificando dependencias de testing..."
python -c "import pytest" 2>/dev/null
if [[ $? -ne 0 ]]; then
    echo "🔧 Instalando dependencias de testing..."
    pip install pytest pytest-cov pytest-asyncio pytest-mock
fi

echo ""

# Opciones de ejecución
COVERAGE="--cov=pos_system --cov-report=html --cov-report=term-missing"
VERBOSE="-v"
PARALLEL="--numprocesses=auto"  # Ejecución paralela si está disponible

# Parsear argumentos
TARGET="tests/"
RUN_COVERAGE=true
RUN_PARALLEL=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --no-coverage)
            RUN_COVERAGE=false
            shift
            ;;
        --parallel)
            RUN_PARALLEL=true
            shift
            ;;
        --specific)
            TARGET="$2"
            shift 2
            ;;
        --help|-h)
            echo "Uso: $0 [opciones] [target]"
            echo ""
            echo "Opciones:"
            echo "  --no-coverage    No generar reporte de cobertura"
            echo "  --parallel        Ejecutar tests en paralelo"
            echo "  --specific FILE   Ejecutar tests específicos"
            echo "  --help, -h        Mostrar esta ayuda"
            echo ""
            echo "Ejemplos:"
            echo "  $0                           # Todos los tests con cobertura"
            echo "  $0 --no-coverage            # Todos sin cobertura"
            echo "  $0 --specific tests/test_auth.py  # Tests específicos"
            exit 0
            ;;
        *)
            echo "Opción desconocida: $1"
            echo "Usa --help para ver las opciones disponibles"
            exit 1
            ;;
    esac
done

# Construir comando pytest
PYTEST_CMD="python -m pytest $VERBOSE"

if [[ "$RUN_COVERAGE" == true ]]; then
    PYTEST_CMD="$PYTEST_CMD $COVERAGE"
fi

if [[ "$RUN_PARALLEL" == true ]]; then
    # Verificar si pytest-xdist está disponible
    python -c "import xdist" 2>/dev/null
    if [[ $? -eq 0 ]]; then
        PYTEST_CMD="$PYTEST_CMD $PARALLEL"
        echo "🚀 Ejecutando en modo paralelo..."
    else
        echo "⚠️  pytest-xdist no disponible, ejecutando secuencialmente"
    fi
fi

PYTEST_CMD="$PYTEST_CMD $TARGET"

# Ejecutar tests
echo "🧪 Ejecutando tests..."
echo "📁 Target: $TARGET"
echo "📊 Coverage: $([[ "$RUN_COVERAGE" == true ]] && echo "Activado" || echo "Desactivado")"
echo "⚡ Paralelo: $([[ "$RUN_PARALLEL" == true ]] && echo "Activado" || echo "Desactivado")"
echo ""

# Timestamp para reportes
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_FILE="test_results_${TIMESTAMP}.log"

# Ejecutar tests y capturar resultados
start_time=$(date +%s)

eval $PYTEST_CMD 2>&1 | tee $LOG_FILE
exit_code=$?

end_time=$(date +%s)
duration=$((end_time - start_time))

echo ""
echo "============================================="
echo "📊 Resumen de Ejecución"
echo "============================================="
echo "⏱️  Duración: ${duration} segundos"
echo "📋 Exit Code: $exit_code"
echo "📄 Log guardado en: $LOG_FILE"

# Interpretar resultados
if [[ $exit_code -eq 0 ]]; then
    echo "✅ Todos los tests pasaron exitosamente"
else
    echo "❌ Algunos tests fallaron"
    echo ""
    echo "🔍 Detalles de fallas:"
    grep -E "(FAILED|ERROR|test_.*\.py::.*failed)" $LOG_FILE | head -10
fi

# Reporte de cobertura si está disponible
if [[ "$RUN_COVERAGE" == true && -d "htmlcov" ]]; then
    echo ""
    echo "📊 Reporte de cobertura generado:"
    echo "📁 HTML: htmlcov/index.html"
    
    # Resumen de cobertura
    if command -v grep >/dev/null 2>&1; then
        COVERAGE_PERCENT=$(grep -o "[0-9]*%" $LOG_FILE | tail -1)
        echo "📈 Cobertura total: $COVERAGE_PERCENT"
        
        # Warning si cobertura es baja
        COVERAGE_NUM=$(echo $COVERAGE_PERCENT | sed 's/%//')
        if [[ $COVERAGE_NUM -lt 70 ]]; then
            echo "⚠️  Advertencia: Cobertura inferior al 70%"
        elif [[ $COVERAGE_NUM -gt 90 ]]; then
            echo "🎉 Excelente: Cobertura superior al 90%"
        fi
    fi
fi

# Análisis de calidad (si flake8 está disponible)
if command -v flake8 >/dev/null 2>&1; then
    echo ""
    echo "🔍 Ejecutando análisis de calidad (flake8)..."
    flake8_output=$(flake8 pos_system/ --count --select=E9,F63,F7,F82 --show-source --statistics 2>/dev/null)
    if [[ -n "$flake8_output" ]]; then
        echo "⚠️  Se encontraron problemas de calidad:"
        echo "$flake8_output"
    else
        echo "✅ Sin problemas críticos de calidad"
    fi
fi

# Sugerencias basadas en resultados
echo ""
echo "💡 Sugerencias:"
if [[ $exit_code -eq 0 ]]; then
    echo "🎯 Tests exitosos - Considera incrementar cobertura"
    echo "📝 Documenta nuevas features antes de implementarlas"
else
    echo "🔧 Revisa los tests fallantes antes de continuar"
    echo "🐛 Corrige los errores identificados"
fi

echo "📖 Para ver reportes detallados:"
if [[ "$RUN_COVERAGE" == true && -d "htmlcov" ]]; then
    echo "   - Cobertura: open htmlcov/index.html"
fi
echo "   - Logs: cat $LOG_FILE"
echo ""
echo "🚀 ¡Sistema POS - Test Suite Completado!"

exit $exit_code