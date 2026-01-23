"""
Unit tests for Invoice Generator Service
Tests PDF generation from sales
"""
import pytest
import os
from datetime import datetime

from pos_system.services.invoice_generator import InvoiceGenerator


@pytest.mark.unit
@pytest.mark.invoice
class TestInvoiceGenerator:
    """Test suite for InvoiceGenerator"""
    
    def test_invoice_generator_initialization(self):
        """Test invoice generator initializes correctly"""
        generator = InvoiceGenerator()
        
        assert generator is not None
        assert generator.styles is not None
        assert generator.output_dir is not None
    
    def test_generate_invoice_success(self, sample_venta, clean_test_files):
        """Test successful invoice PDF generation"""
        generator = InvoiceGenerator()
        
        # Generate invoice
        pdf_path = generator.generate_invoice(
            venta_id=sample_venta.id,
            save_path="./test_factura.pdf"
        )
        
        assert pdf_path is not None
        assert os.path.exists(pdf_path)
        assert pdf_path.endswith('.pdf')
        
        # Verify file size (PDF should have content)
        file_size = os.path.getsize(pdf_path)
        assert file_size > 1000  # At least 1KB
    
    def test_generate_invoice_invalid_venta_id(self):
        """Test invoice generation with invalid sale ID"""
        generator = InvoiceGenerator()
        
        with pytest.raises(Exception):
            generator.generate_invoice(
                venta_id="nonexistent-id",
                save_path="./test_factura.pdf"
            )
    
    def test_generate_invoice_auto_path(self, sample_venta, clean_test_files):
        """Test invoice generation with automatic path"""
        generator = InvoiceGenerator()
        
        # Generate invoice without specifying path
        pdf_path = generator.generate_invoice(venta_id=sample_venta.id)
        
        assert pdf_path is not None
        assert os.path.exists(pdf_path)
        assert 'facturas' in pdf_path
    
    def test_get_recent_sales_for_invoicing(self, sample_venta):
        """Test getting recent sales for invoicing"""
        generator = InvoiceGenerator()
        
        sales = generator.get_recent_sales_for_invoicing(limit=10)
        
        assert len(sales) > 0
        assert any(s['id'] == sample_venta.id for s in sales)
        assert all('id' in s for s in sales)
        assert all('fecha' in s for s in sales)
        assert all('total' in s for s in sales)
